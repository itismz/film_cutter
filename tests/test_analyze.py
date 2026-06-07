from pathlib import Path

import numpy as np
import pytest
import tifffile

from filmcut.analyze import AnalyzeError, AnalyzeOptions, analyze_source
from filmcut.manifest import load_manifest
from filmcut.models import CropBox, DetectionParams
from tests.fixtures import make_two_strip_negative_scan


def test_analyze_source_writes_manifest_and_overlay(tmp_path: Path):
    source = tmp_path / "scan.tiff"
    out_dir = tmp_path / "runs" / "scan"
    tifffile.imwrite(source, make_two_strip_negative_scan())

    manifest_path = analyze_source(
        AnalyzeOptions(
            source=source,
            out_dir=out_dir,
            expected_strips=2,
            start_index=1,
            min_frame_height=35,
            margin=2,
            strip_threshold=0.08,
            separator_threshold=0.12,
            preview_max_size=240,
        )
    )

    manifest = load_manifest(manifest_path)
    assert manifest.source_path == str(source)
    assert manifest.source_width == 180
    assert manifest.source_height == 240
    assert manifest.bit_depth == 16
    assert manifest.preview_path == str(out_dir / "preview.png")
    assert manifest.params == DetectionParams(
        expected_strips=2,
        start_index=1,
        min_frame_height=35,
        margin=2,
        strip_threshold=0.08,
        separator_threshold=0.12,
        preview_max_size=240,
    )
    assert manifest.warnings == []
    assert len(manifest.frames) == 6
    assert manifest.frames[0].negative_name == "0001_neg.tiff"
    assert manifest.frames[0].positive_name == "0001.tiff"
    assert manifest.frames[0].crop == CropBox(left=8, top=7, right=72, bottom=63)
    assert manifest.frames[-1].negative_name == "0006_neg.tiff"
    assert manifest.frames[-1].positive_name == "0006.tiff"
    assert manifest.frames[-1].crop == CropBox(left=98, top=147, right=162, bottom=203)
    assert (out_dir / "preview.png").exists()
    assert (out_dir / "overlay.png").exists()


def test_analyze_source_raises_when_no_frames_are_detected(tmp_path: Path):
    source = tmp_path / "blank.tiff"
    out_dir = tmp_path / "runs" / "blank"
    tifffile.imwrite(source, np.zeros((80, 80, 3), dtype=np.uint16))

    with pytest.raises(AnalyzeError, match="No usable frames detected"):
        analyze_source(
            AnalyzeOptions(
                source=source,
                out_dir=out_dir,
                expected_strips=2,
                start_index=1,
                min_frame_height=35,
                margin=2,
                strip_threshold=0.08,
                separator_threshold=0.12,
                preview_max_size=80,
            )
        )

    assert not (out_dir / "frames.json").exists()


def test_analyze_source_removes_stale_outputs_when_rerun_detects_no_frames(tmp_path: Path):
    good_source = tmp_path / "scan.tiff"
    blank_source = tmp_path / "blank.tiff"
    out_dir = tmp_path / "runs" / "scan"
    tifffile.imwrite(good_source, make_two_strip_negative_scan())
    tifffile.imwrite(blank_source, np.zeros((80, 80, 3), dtype=np.uint16))

    analyze_source(
        AnalyzeOptions(
            source=good_source,
            out_dir=out_dir,
            expected_strips=2,
            start_index=1,
            min_frame_height=35,
            margin=2,
            strip_threshold=0.08,
            separator_threshold=0.12,
            preview_max_size=240,
        )
    )
    assert (out_dir / "frames.json").exists()
    assert (out_dir / "overlay.png").exists()

    with pytest.raises(AnalyzeError, match="No usable frames detected"):
        analyze_source(
            AnalyzeOptions(
                source=blank_source,
                out_dir=out_dir,
                expected_strips=2,
                start_index=1,
                min_frame_height=35,
                margin=2,
                strip_threshold=0.08,
                separator_threshold=0.12,
                preview_max_size=80,
            )
        )

    assert not (out_dir / "frames.json").exists()
    assert not (out_dir / "overlay.png").exists()


@pytest.mark.parametrize("source_name, contents", [("missing.tiff", None), ("not-tiff.txt", b"not a tiff")])
def test_analyze_source_reports_unreadable_source_and_removes_stale_outputs(
    tmp_path: Path,
    source_name: str,
    contents: bytes | None,
):
    out_dir = tmp_path / "runs" / "scan"
    out_dir.mkdir(parents=True)
    out_dir.joinpath("frames.json").write_text("stale", encoding="utf-8")
    out_dir.joinpath("overlay.png").write_bytes(b"stale")
    source = tmp_path / source_name
    if contents is not None:
        source.write_bytes(contents)

    with pytest.raises(AnalyzeError, match="Cannot read source TIFF"):
        analyze_source(
            AnalyzeOptions(
                source=source,
                out_dir=out_dir,
                expected_strips=2,
                start_index=1,
                min_frame_height=35,
                margin=2,
                strip_threshold=0.08,
                separator_threshold=0.12,
                preview_max_size=80,
            )
        )

    assert not (out_dir / "frames.json").exists()
    assert not (out_dir / "overlay.png").exists()


def test_analyze_source_uses_source_dimensions_for_downsampled_crops(tmp_path: Path):
    source = tmp_path / "edge.tiff"
    out_dir = tmp_path / "runs" / "edge"
    image = np.zeros((50, 20, 3), dtype=np.uint16)
    image[30:50, :] = 50000
    tifffile.imwrite(source, image)

    manifest_path = analyze_source(
        AnalyzeOptions(
            source=source,
            out_dir=out_dir,
            expected_strips=1,
            start_index=7,
            min_frame_height=8,
            margin=0,
            strip_threshold=0.08,
            separator_threshold=0.12,
            preview_max_size=21,
        )
    )

    manifest = load_manifest(manifest_path)
    assert len(manifest.frames) == 1
    assert manifest.source_width == 20
    assert manifest.source_height == 50
    assert manifest.frames[0].index == 7
    assert manifest.frames[0].crop.right == 20
    assert manifest.frames[0].crop.bottom == 50

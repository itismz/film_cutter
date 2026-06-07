from pathlib import Path

from dataclasses import replace

import numpy as np
import pytest
import tifffile

from filmcut.analyze import AnalyzeOptions, analyze_source
from filmcut.export import ExportError, ExportOptions, export_frames
from filmcut.imaging import convert_negative_to_positive
from filmcut.manifest import load_manifest, save_manifest
from filmcut.models import CropBox, DetectionParams, FilmFrame, FilmManifest
from tests.fixtures import make_two_strip_negative_scan


def test_export_frames_writes_negative_and_positive_pairs(tmp_path: Path):
    source = tmp_path / "scan.tiff"
    run_dir = tmp_path / "runs" / "scan"
    out_dir = tmp_path / "output"
    tifffile.imwrite(source, make_two_strip_negative_scan())
    manifest_path = analyze_source(
        AnalyzeOptions(
            source=source,
            out_dir=run_dir,
            expected_strips=2,
            start_index=1,
            min_frame_height=35,
            margin=2,
            strip_threshold=0.08,
            separator_threshold=0.12,
            preview_max_size=240,
        )
    )

    written = export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))
    manifest = load_manifest(manifest_path)
    first_frame = manifest.frames[0]
    source_image = tifffile.imread(source)
    source_crop = source_image[
        first_frame.crop.top:first_frame.crop.bottom,
        first_frame.crop.left:first_frame.crop.right,
    ]
    negative = tifffile.imread(out_dir / first_frame.negative_name)
    positive = tifffile.imread(out_dir / first_frame.positive_name)

    assert len(written) == len(manifest.frames) * 2
    for frame_index, frame in enumerate(manifest.frames):
        assert written[frame_index * 2] == out_dir / frame.negative_name
        assert written[frame_index * 2 + 1] == out_dir / frame.positive_name
    np.testing.assert_array_equal(negative, source_crop)
    assert not np.array_equal(positive, negative)
    np.testing.assert_array_equal(positive, convert_negative_to_positive(source_crop))


@pytest.mark.parametrize("negative_name", ["../outside.tiff", "/tmp/outside.tiff"])
def test_export_frames_rejects_unsafe_output_names_before_writing(tmp_path: Path, negative_name: str):
    source = _write_source(tmp_path)
    manifest = _manifest(source, [replace(_frame(1), negative_name=negative_name)])
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="Invalid output filename"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    assert not list(tmp_path.rglob("*_neg.tiff"))
    assert not list(tmp_path.rglob("0001.tiff"))


def test_export_frames_rejects_empty_output_name_before_writing(tmp_path: Path):
    source = _write_source(tmp_path)
    manifest = _manifest(source, [replace(_frame(1), negative_name="")])
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="Invalid output filename"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


@pytest.mark.parametrize("negative_name", [None, 123])
def test_export_frames_rejects_non_string_output_name_before_writing(tmp_path: Path, negative_name):
    source = _write_source(tmp_path)
    manifest = _manifest(source, [replace(_frame(1), negative_name=negative_name)])
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="Invalid output filename"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_rejects_duplicate_resolved_targets_before_writing(tmp_path: Path):
    source = _write_source(tmp_path)
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    shared_target = out_dir / "shared.tiff"
    out_dir.joinpath("0001_neg.tiff").symlink_to(shared_target)
    out_dir.joinpath("0001.tiff").symlink_to(shared_target)
    manifest = _manifest(source, [_frame(1)])
    manifest_path = tmp_path / "frames.json"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="Duplicate output target"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    assert not shared_target.exists()


def test_export_frames_rejects_case_insensitive_duplicate_targets_before_writing(tmp_path: Path):
    source = _write_source(tmp_path)
    manifest = _manifest(
        source,
        [
            replace(
                _frame(1),
                negative_name="Same.tiff",
                positive_name="same.tiff",
            )
        ],
    )
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="Duplicate output target"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_rejects_existing_output_file_before_writing(tmp_path: Path):
    source = _write_source(tmp_path)
    manifest = _manifest(source, [_frame(1)])
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    out_dir.mkdir()
    existing = out_dir / "0001_neg.tiff"
    existing.write_bytes(b"do-not-overwrite")
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="Output target already exists"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    assert existing.read_bytes() == b"do-not-overwrite"
    assert not (out_dir / "0001.tiff").exists()


def test_export_frames_rejects_invalid_crop_before_writing_partial_output(tmp_path: Path):
    source = _write_source(tmp_path)
    manifest = _manifest(source, [_frame(1), _frame(2, crop=CropBox(left=3, top=0, right=3, bottom=4))])
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="Invalid crop"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_rejects_out_of_bounds_crop_before_writing_partial_output(tmp_path: Path):
    source = _write_source(tmp_path)
    manifest = _manifest(source, [_frame(1), _frame(2, crop=CropBox(left=0, top=0, right=11, bottom=4))])
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="outside source bounds"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_rejects_float_crop_coordinate_before_writing_partial_output(tmp_path: Path):
    source = _write_source(tmp_path)
    manifest = _manifest(source, [_frame(1), _frame(2, crop=CropBox(left=0.5, top=0, right=4, bottom=4))])
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="Invalid crop coordinate"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_rejects_source_dimension_mismatch(tmp_path: Path):
    source = _write_source(tmp_path)
    manifest = replace(_manifest(source, [_frame(1)]), source_width=11)
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="Source metadata mismatch"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_rejects_float_source_before_writing_partial_output(tmp_path: Path):
    source = tmp_path / "float.tiff"
    tifffile.imwrite(source, np.zeros((8, 10, 3), dtype=np.float32), photometric="rgb")
    manifest = replace(_manifest(source, [_frame(1)]), bit_depth=32)
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="integer"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_rejects_signed_integer_source_before_writing_partial_output(tmp_path: Path):
    source = tmp_path / "signed.tiff"
    tifffile.imwrite(source, np.zeros((8, 10, 3), dtype=np.int16), photometric="rgb")
    manifest = _manifest(source, [_frame(1)])
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="unsigned integer"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_rejects_source_path_mismatch_when_both_paths_resolve(tmp_path: Path):
    source = _write_source(tmp_path)
    other_source = tmp_path / "other.tiff"
    tifffile.imwrite(other_source, np.zeros((8, 10, 3), dtype=np.uint16))
    manifest = _manifest(other_source, [_frame(1)])
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="Source path mismatch"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_rejects_unresolved_manifest_source_path_before_writing(tmp_path: Path):
    source = _write_source(tmp_path)
    missing_source = tmp_path / "missing-same-shape.tiff"
    manifest = _manifest(missing_source, [_frame(1)])
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="Source path mismatch"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_reports_invalid_manifest_json_as_export_error(tmp_path: Path):
    source = _write_source(tmp_path)
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    manifest_path.write_text("{not-json", encoding="utf-8")

    with pytest.raises(ExportError, match="Invalid frame manifest"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_reports_missing_manifest_key_as_export_error(tmp_path: Path):
    source = _write_source(tmp_path)
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    manifest_path.write_text("{}", encoding="utf-8")

    with pytest.raises(ExportError, match="Invalid frame manifest"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_reports_missing_source_as_export_error(tmp_path: Path):
    source = tmp_path / "missing.tiff"
    manifest = _manifest(source, [_frame(1)])
    manifest_path = tmp_path / "frames.json"
    out_dir = tmp_path / "output"
    save_manifest(manifest, manifest_path)

    with pytest.raises(ExportError, match="Cannot read source TIFF"):
        export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    _assert_no_tiff_outputs(out_dir)


def test_export_frames_accepts_manifest_created_with_relative_source_from_different_cwd(
    tmp_path: Path,
    monkeypatch,
):
    source = tmp_path / "scan.tiff"
    out_dir = tmp_path / "output"
    tifffile.imwrite(source, make_two_strip_negative_scan())
    monkeypatch.chdir(tmp_path)
    manifest_path = analyze_source(
        AnalyzeOptions(
            source=Path("scan.tiff"),
            out_dir=Path("run"),
            expected_strips=2,
            start_index=1,
            min_frame_height=35,
            margin=2,
            strip_threshold=0.08,
            separator_threshold=0.12,
            preview_max_size=240,
        )
    )

    written = export_frames(ExportOptions(source=source, frames=tmp_path / manifest_path, out_dir=out_dir))

    assert out_dir.joinpath("0001_neg.tiff").exists()
    assert out_dir.joinpath("0001.tiff").exists()
    assert len(written) == 12


def _assert_no_tiff_outputs(out_dir: Path) -> None:
    if not out_dir.exists():
        return
    assert not list(out_dir.glob("*.tiff"))


def _write_source(tmp_path: Path) -> Path:
    source = tmp_path / "source.tiff"
    image = np.arange(8 * 10 * 3, dtype=np.uint16).reshape((8, 10, 3))
    tifffile.imwrite(source, image)
    return source


def _manifest(source: Path, frames: list[FilmFrame]) -> FilmManifest:
    return FilmManifest(
        source_path=str(source),
        source_width=10,
        source_height=8,
        bit_depth=16,
        preview_path="preview.png",
        params=DetectionParams(expected_strips=1, start_index=1, min_frame_height=1, margin=0),
        warnings=[],
        frames=frames,
    )


def _frame(
    index: int,
    *,
    crop: CropBox = CropBox(left=0, top=0, right=4, bottom=4),
    negative_name: str | None = None,
    positive_name: str | None = None,
) -> FilmFrame:
    return FilmFrame(
        index=index,
        strip_index=0,
        crop=crop,
        preview_crop=crop,
        confidence=1.0,
        negative_name=negative_name or f"{index:04d}_neg.tiff",
        positive_name=positive_name or f"{index:04d}.tiff",
    )

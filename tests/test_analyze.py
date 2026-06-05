from pathlib import Path

import tifffile

from filmcut.analyze import AnalyzeOptions, analyze_source
from filmcut.manifest import load_manifest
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
    assert len(manifest.frames) == 6
    assert (out_dir / "preview.png").exists()
    assert (out_dir / "overlay.png").exists()

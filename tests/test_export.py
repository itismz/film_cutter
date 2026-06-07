from pathlib import Path

import tifffile

from filmcut.analyze import AnalyzeOptions, analyze_source
from filmcut.export import ExportOptions, export_frames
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

    assert out_dir.joinpath("0001_neg.tiff").exists()
    assert out_dir.joinpath("0001.tiff").exists()
    assert "0001_neg.tiff" in [path.name for path in written]
    assert "0001.tiff" in [path.name for path in written]

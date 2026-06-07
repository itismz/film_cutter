from pathlib import Path

from filmcut.manifest import save_manifest
from filmcut.models import CropBox, DetectionParams, FilmFrame, FilmManifest
from filmcut.preview import build_preview_html, write_preview_html


def sample_manifest() -> FilmManifest:
    return FilmManifest(
        source_path="scan.tiff",
        source_width=100,
        source_height=200,
        bit_depth=16,
        preview_path="preview.png",
        params=DetectionParams(expected_strips=2, start_index=1, min_frame_height=35, margin=2),
        warnings=[],
        frames=[
            FilmFrame(
                index=1,
                strip_index=0,
                crop=CropBox(10, 20, 60, 80),
                preview_crop=CropBox(1, 2, 6, 8),
                confidence=0.9,
                negative_name="0001_neg.tiff",
                positive_name="0001.tiff",
            )
        ],
    )


def test_build_preview_html_includes_image_and_frame_table():
    html = build_preview_html(sample_manifest(), image_src="preview.png")

    assert "preview.png" in html
    assert "0001_neg.tiff" in html
    assert "confidence" in html


def test_write_preview_html_writes_file_next_to_manifest(tmp_path: Path):
    manifest_path = tmp_path / "frames.json"
    save_manifest(sample_manifest(), manifest_path)

    html_path = write_preview_html(manifest_path)

    assert html_path == tmp_path / "preview.html"
    assert html_path.exists()

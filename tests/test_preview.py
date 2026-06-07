from pathlib import Path

from dataclasses import replace

import pytest

from filmcut.manifest import save_manifest
from filmcut.models import CropBox, DetectionParams, FilmFrame, FilmManifest, FilmWarning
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
    html = build_preview_html(sample_manifest(), image_src="overlay.png")

    assert "overlay.png" in html
    assert "0001_neg.tiff" in html
    assert "confidence" in html


def test_build_preview_html_escapes_manifest_strings():
    manifest = sample_manifest()
    manifest = replace(
        manifest,
        source_path="<scan>",
        warnings=[FilmWarning(code="<warn>", message='"check"')],
        frames=[replace(manifest.frames[0], negative_name="<neg>.tiff")],
    )

    html = build_preview_html(manifest, image_src='overlay "1".png')

    assert "&lt;scan&gt;" in html
    assert "&lt;warn&gt;" in html
    assert "&quot;check&quot;" in html
    assert "&lt;neg&gt;.tiff" in html
    assert "overlay &quot;1&quot;.png" in html


def test_write_preview_html_writes_file_next_to_manifest(tmp_path: Path):
    manifest_path = tmp_path / "frames.json"
    save_manifest(sample_manifest(), manifest_path)

    html_path = write_preview_html(manifest_path)

    assert html_path == tmp_path / "preview.html"
    assert html_path.exists()
    assert 'src="overlay.png"' in html_path.read_text(encoding="utf-8")


def test_write_preview_html_reports_invalid_manifest_json(tmp_path: Path):
    from filmcut.preview import PreviewError

    manifest_path = tmp_path / "frames.json"
    manifest_path.write_text("{not-json", encoding="utf-8")

    with pytest.raises(PreviewError, match="Invalid frame manifest"):
        write_preview_html(manifest_path)

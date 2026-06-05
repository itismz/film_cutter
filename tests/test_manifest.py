from pathlib import Path

from filmcut.manifest import load_manifest, save_manifest
from filmcut.models import CropBox, DetectionParams, FilmFrame, FilmManifest, FilmWarning


def sample_manifest() -> FilmManifest:
    return FilmManifest(
        source_path="001.tiff",
        source_width=5995,
        source_height=22362,
        bit_depth=16,
        preview_path="runs/001/preview.png",
        params=DetectionParams(expected_strips=2, start_index=1, min_frame_height=400, margin=20),
        warnings=[FilmWarning(code="low_confidence", message="Frame 1 has weak separator", frame_index=1)],
        frames=[
            FilmFrame(
                index=1,
                strip_index=0,
                crop=CropBox(left=10, top=20, right=110, bottom=220),
                preview_crop=CropBox(left=1, top=2, right=11, bottom=22),
                confidence=0.87,
                negative_name="0001_neg.tiff",
                positive_name="0001.tiff",
            )
        ],
    )


def test_manifest_json_round_trip(tmp_path: Path):
    path = tmp_path / "frames.json"
    original = sample_manifest()

    save_manifest(original, path)
    loaded = load_manifest(path)

    assert loaded == original

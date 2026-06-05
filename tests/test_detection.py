import numpy as np
import pytest

from filmcut.detection import DetectionConfig, detect_frames
from filmcut.models import CropBox
from tests.fixtures import make_two_strip_negative_scan


def _max_pool_half(image: np.ndarray) -> np.ndarray:
    return image.reshape(120, 2, 90, 2, 3).max(axis=(1, 3))


def test_detect_frames_finds_two_vertical_strips_and_six_frames():
    image = make_two_strip_negative_scan()
    result = detect_frames(
        image,
        scale=1.0,
        config=DetectionConfig(expected_strips=2, start_index=1, min_frame_height=35, margin=2),
    )

    assert len(result.frames) == 6
    assert [frame.index for frame in result.frames] == [1, 2, 3, 4, 5, 6]
    assert [frame.strip_index for frame in result.frames] == [0, 0, 0, 1, 1, 1]
    assert result.warnings == []

    first = result.frames[0]
    assert first.preview_crop == CropBox(left=8, top=7, right=72, bottom=63)
    assert first.crop == CropBox(left=8, top=7, right=72, bottom=63)
    assert first.negative_name == "0001_neg.tiff"
    assert first.positive_name == "0001.tiff"

    last = result.frames[-1]
    assert last.preview_crop == CropBox(left=98, top=147, right=162, bottom=203)
    assert last.crop == CropBox(left=98, top=147, right=162, bottom=203)
    assert last.negative_name == "0006_neg.tiff"
    assert last.positive_name == "0006.tiff"


def test_detect_frames_warns_when_expected_strip_count_differs():
    image = make_two_strip_negative_scan()
    result = detect_frames(
        image,
        scale=1.0,
        config=DetectionConfig(expected_strips=3, start_index=1, min_frame_height=35, margin=2),
    )

    assert any(warning.code == "strip_count_mismatch" for warning in result.warnings)


def test_detect_frames_scales_margin_from_original_pixels_to_preview_pixels():
    image = _max_pool_half(make_two_strip_negative_scan())
    result = detect_frames(
        image,
        scale=0.5,
        config=DetectionConfig(expected_strips=2, start_index=10, min_frame_height=35, margin=4),
    )

    assert len(result.frames) == 4

    first = result.frames[0]
    assert first.index == 10
    assert first.strip_index == 0
    assert first.preview_crop == CropBox(left=3, top=34, right=37, bottom=66)
    assert first.crop == CropBox(left=6, top=68, right=74, bottom=132)
    assert first.negative_name == "0010_neg.tiff"
    assert first.positive_name == "0010.tiff"

    top_edge = result.frames[2]
    assert top_edge.index == 12
    assert top_edge.strip_index == 1
    assert top_edge.preview_crop == CropBox(left=48, top=2, right=82, bottom=33)
    assert top_edge.crop == CropBox(left=96, top=4, right=164, bottom=66)


def test_detect_frames_rejects_non_positive_scale_before_detecting_frames():
    image = np.zeros((24, 18, 3), dtype=np.uint16)

    with pytest.raises(ValueError, match="Scale must be positive"):
        detect_frames(image, scale=0, config=DetectionConfig())

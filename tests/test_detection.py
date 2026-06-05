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


def test_detect_frames_scales_down_preview_and_preserves_original_pixel_margin():
    image = _max_pool_half(make_two_strip_negative_scan())
    result = detect_frames(
        image,
        scale=0.5,
        config=DetectionConfig(expected_strips=2, start_index=10, min_frame_height=35, margin=5),
    )

    assert len(result.frames) == 6
    assert [frame.index for frame in result.frames] == [10, 11, 12, 13, 14, 15]
    assert [frame.strip_index for frame in result.frames] == [0, 0, 0, 1, 1, 1]

    first = result.frames[0]
    assert first.crop == CropBox(left=5, top=5, right=75, bottom=65)
    assert first.negative_name == "0010_neg.tiff"
    assert first.positive_name == "0010.tiff"

    middle = result.frames[1]
    assert middle.crop == CropBox(left=5, top=67, right=75, bottom=133)
    assert middle.negative_name == "0011_neg.tiff"
    assert middle.positive_name == "0011.tiff"

    last = result.frames[-1]
    assert last.crop == CropBox(left=95, top=145, right=165, bottom=205)
    assert last.negative_name == "0015_neg.tiff"
    assert last.positive_name == "0015.tiff"


def test_detect_frames_applies_fractional_scale_margin_in_original_pixels():
    image = np.zeros((20, 20, 3), dtype=np.uint16)
    image[4:14, 5:15] = 40000

    result = detect_frames(
        image,
        scale=0.1,
        config=DetectionConfig(expected_strips=1, start_index=1, min_frame_height=20, margin=1),
    )

    assert len(result.frames) == 1
    assert result.frames[0].crop == CropBox(left=49, top=29, right=151, bottom=151)
    assert result.warnings == []


def test_detect_frames_warns_when_original_margin_is_clipped():
    image = make_two_strip_negative_scan()
    result = detect_frames(
        image,
        scale=1.0,
        config=DetectionConfig(expected_strips=2, start_index=1, min_frame_height=35, margin=20),
    )

    assert any(warning.code == "crop_clipped" and warning.frame_index == 1 for warning in result.warnings)


def test_detect_frames_uses_source_dimensions_for_original_crop_bounds():
    image = np.zeros((90, 90, 3), dtype=np.uint16)
    image[80:90, 80:90] = 40000

    inferred_bounds = detect_frames(
        image,
        scale=0.9,
        config=DetectionConfig(expected_strips=1, start_index=1, min_frame_height=8, margin=1),
    )
    assert inferred_bounds.frames[0].crop.right == 100
    assert inferred_bounds.frames[0].crop.bottom == 100
    assert any(warning.code == "crop_clipped" for warning in inferred_bounds.warnings)

    source_bounds = detect_frames(
        image,
        scale=0.9,
        config=DetectionConfig(
            expected_strips=1,
            start_index=1,
            min_frame_height=8,
            margin=1,
            source_width=101,
            source_height=101,
        ),
    )

    assert len(source_bounds.frames) == 1
    assert source_bounds.frames[0].crop.right == 101
    assert source_bounds.frames[0].crop.bottom == 101
    assert any(warning.code == "crop_clipped" for warning in source_bounds.warnings)


def test_detect_frames_maps_preview_edge_to_provided_source_edge_without_margin():
    image = np.zeros((90, 90, 3), dtype=np.uint16)
    image[80:90, 80:90] = 40000

    result = detect_frames(
        image,
        scale=0.9,
        config=DetectionConfig(
            expected_strips=1,
            start_index=1,
            min_frame_height=8,
            margin=0,
            source_width=101,
            source_height=101,
        ),
    )

    assert len(result.frames) == 1
    assert result.frames[0].crop.right == 101
    assert result.frames[0].crop.bottom == 101
    assert result.warnings == []


@pytest.mark.parametrize(
    ("source_width", "source_height"),
    [(0, 101), (101, 0), (-1, 101), (101, -1)],
)
def test_detect_frames_rejects_non_positive_source_dimensions(source_width: int, source_height: int):
    image = np.zeros((90, 90, 3), dtype=np.uint16)

    with pytest.raises(ValueError, match="Source dimensions must be positive"):
        detect_frames(
            image,
            scale=0.9,
            config=DetectionConfig(source_width=source_width, source_height=source_height),
        )


@pytest.mark.parametrize("scale", [0, -1, np.nan, np.inf, -np.inf])
def test_detect_frames_rejects_invalid_scale_before_detecting_frames(scale: float):
    image = np.zeros((24, 18, 3), dtype=np.uint16)

    with pytest.raises(ValueError, match="Scale must be positive"):
        detect_frames(image, scale=scale, config=DetectionConfig())

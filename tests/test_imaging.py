from pathlib import Path

import numpy as np
import pytest
import tifffile

from filmcut.imaging import (
    convert_negative_to_positive,
    crop_tiff,
    read_preview_array,
    read_tiff_metadata,
    write_positive_tiff,
)
from filmcut.models import CropBox


def test_convert_negative_to_positive_inverts_and_stretches_uint16():
    inverted_values = np.arange(10000, 20100, 100, dtype=np.uint16)
    crop = (np.iinfo(np.uint16).max - inverted_values).reshape((1, 101, 1))
    positive = convert_negative_to_positive(crop)

    assert positive.dtype == np.uint16
    assert positive.shape == crop.shape
    assert positive[0, 0, 0] == 0
    assert positive[0, -1, 0] == 65535
    assert positive.min() == 0
    assert positive.max() == 65535


def test_read_tiff_metadata_reports_shape_and_bit_depth(tmp_path: Path):
    path = tmp_path / "sample.tiff"
    tifffile.imwrite(path, np.zeros((12, 10, 3), dtype=np.uint16))

    metadata = read_tiff_metadata(path)

    assert metadata.width == 10
    assert metadata.height == 12
    assert metadata.bit_depth == 16


def test_read_preview_array_rejects_non_positive_max_size(tmp_path: Path):
    path = tmp_path / "sample.tiff"
    tifffile.imwrite(path, np.zeros((12, 10, 3), dtype=np.uint16))

    with pytest.raises(ValueError, match="max_size must be positive"):
        read_preview_array(path, 0)


def test_read_preview_array_rejects_unsupported_tiff_axes(tmp_path: Path):
    path = tmp_path / "volume.tiff"
    tifffile.imwrite(path, np.zeros((2, 4, 5), dtype=np.uint16), metadata={"axes": "ZYX"})

    with pytest.raises(ValueError, match="Unsupported TIFF axes"):
        read_preview_array(path, 100)


def test_crop_tiff_writes_requested_region(tmp_path: Path):
    source = tmp_path / "source.tiff"
    target = tmp_path / "crop.tiff"
    image = np.arange(8 * 10 * 3, dtype=np.uint16).reshape((8, 10, 3))
    tifffile.imwrite(source, image)

    crop_tiff(source, CropBox(left=2, top=1, right=7, bottom=5), target)
    written = tifffile.imread(target)

    assert written.shape == (4, 5, 3)
    np.testing.assert_array_equal(written, image[1:5, 2:7])


@pytest.mark.parametrize(
    "box",
    [
        CropBox(left=-1, top=0, right=3, bottom=3),
        CropBox(left=0, top=-1, right=3, bottom=3),
        CropBox(left=0, top=0, right=11, bottom=3),
        CropBox(left=0, top=0, right=3, bottom=9),
        CropBox(left=3, top=0, right=3, bottom=3),
        CropBox(left=0, top=3, right=3, bottom=3),
    ],
)
def test_crop_tiff_rejects_invalid_crop_boxes(tmp_path: Path, box: CropBox):
    source = tmp_path / "source.tiff"
    target = tmp_path / "crop.tiff"
    tifffile.imwrite(source, np.zeros((8, 10, 3), dtype=np.uint16))

    with pytest.raises(ValueError):
        crop_tiff(source, box, target)


@pytest.mark.parametrize(
    "box",
    [
        CropBox(left=-1, top=0, right=3, bottom=3),
        CropBox(left=0, top=-1, right=3, bottom=3),
        CropBox(left=0, top=0, right=11, bottom=3),
        CropBox(left=0, top=0, right=3, bottom=9),
        CropBox(left=3, top=0, right=3, bottom=3),
        CropBox(left=0, top=3, right=3, bottom=3),
    ],
)
def test_write_positive_tiff_rejects_invalid_crop_boxes(tmp_path: Path, box: CropBox):
    source = tmp_path / "source.tiff"
    target = tmp_path / "positive.tiff"
    tifffile.imwrite(source, np.zeros((8, 10, 3), dtype=np.uint16))

    with pytest.raises(ValueError):
        write_positive_tiff(source, box, target)


def test_planar_rgb_tiff_metadata_and_crop_use_image_axes(tmp_path: Path):
    source = tmp_path / "planar.tiff"
    target = tmp_path / "crop.tiff"
    image = np.arange(3 * 4 * 5, dtype=np.uint16).reshape((3, 4, 5))
    tifffile.imwrite(source, image, photometric="rgb", planarconfig="separate")

    metadata = read_tiff_metadata(source)
    crop_tiff(source, CropBox(left=1, top=1, right=4, bottom=3), target)
    written = tifffile.imread(target)

    assert metadata.width == 5
    assert metadata.height == 4
    assert written.shape == (2, 3, 3)
    np.testing.assert_array_equal(written, np.moveaxis(image, 0, -1)[1:3, 1:4])

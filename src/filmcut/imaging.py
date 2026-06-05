from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
import tifffile

from filmcut.models import CropBox, FilmFrame


@dataclass(frozen=True)
class TiffMetadata:
    width: int
    height: int
    bit_depth: int


def read_tiff_metadata(path: str | Path) -> TiffMetadata:
    with tifffile.TiffFile(path) as tif:
        page = tif.pages[0]
        height = page.imagelength
        width = page.imagewidth
        dtype = page.dtype
    return TiffMetadata(width=width, height=height, bit_depth=np.dtype(dtype).itemsize * 8)


def read_preview_array(path: str | Path, max_size: int) -> tuple[np.ndarray, float]:
    if max_size <= 0:
        raise ValueError("max_size must be positive")

    image = _read_supported_tiff_array(path)
    height, width = image.shape[:2]
    scale = min(max_size / max(width, height), 1.0)
    if scale == 1.0:
        return image, 1.0

    pil = _to_preview_pil(image)
    resized = pil.resize((max(1, int(width * scale)), max(1, int(height * scale))), Image.Resampling.LANCZOS)
    return np.asarray(resized), scale


def save_preview_png(array: np.ndarray, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    _to_preview_pil(array).save(target)


def draw_overlay(preview: np.ndarray, frames: list[FilmFrame], path: str | Path) -> None:
    image = _to_preview_pil(preview).convert("RGB")
    draw = ImageDraw.Draw(image)
    for frame in frames:
        box = frame.preview_crop
        color = "lime" if frame.confidence >= 0.7 else "yellow"
        draw.rectangle((box.left, box.top, box.right, box.bottom), outline=color, width=2)
        draw.text((box.left + 4, box.top + 4), f"{frame.index:04d}", fill=color)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target)


def crop_tiff(source: str | Path, box: CropBox, target: str | Path) -> None:
    image = _read_supported_tiff_array(source)
    _validate_crop_box(box, width=image.shape[1], height=image.shape[0])
    crop = image[box.top:box.bottom, box.left:box.right]
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    tifffile.imwrite(target, crop)


def write_positive_tiff(source: str | Path, box: CropBox, target: str | Path) -> None:
    image = _read_supported_tiff_array(source)
    _validate_crop_box(box, width=image.shape[1], height=image.shape[0])
    crop = image[box.top:box.bottom, box.left:box.right]
    positive = convert_negative_to_positive(crop)
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    tifffile.imwrite(target, positive)


def convert_negative_to_positive(crop: np.ndarray) -> np.ndarray:
    if not np.issubdtype(crop.dtype, np.integer):
        raise TypeError(f"Expected integer image data, got {crop.dtype}")

    max_value = np.iinfo(crop.dtype).max
    inverted = max_value - crop
    working = inverted.astype(np.float32)
    low = np.percentile(working, 1)
    high = np.percentile(working, 99)
    if high <= low:
        return inverted.astype(crop.dtype)

    stretched = np.clip((working - low) / (high - low), 0, 1)
    return (stretched * max_value).round().astype(crop.dtype)


def _read_supported_tiff_array(path: str | Path) -> np.ndarray:
    with tifffile.TiffFile(path) as tif:
        series = tif.series[0]
        axes = series.axes
        image = series.asarray()
    return _normalize_tiff_axes(image, axes)


def _normalize_tiff_axes(image: np.ndarray, axes: str) -> np.ndarray:
    if axes == "YX":
        return image
    if axes == "YXS":
        return image
    if axes == "SYX":
        return np.moveaxis(image, 0, -1)
    raise ValueError(f"Unsupported TIFF axes {axes!r}; expected YX, YXS, or SYX")


def _validate_crop_box(box: CropBox, *, width: int, height: int) -> None:
    if (
        box.left < 0
        or box.top < 0
        or box.right > width
        or box.bottom > height
        or box.right <= box.left
        or box.bottom <= box.top
    ):
        raise ValueError(
            f"Invalid crop box {box}; expected 0 <= left < right <= {width} "
            f"and 0 <= top < bottom <= {height}"
        )


def _to_preview_pil(array: np.ndarray) -> Image.Image:
    if array.dtype == np.uint8:
        preview = array
    elif np.issubdtype(array.dtype, np.integer):
        max_value = np.iinfo(array.dtype).max
        preview = np.clip(array.astype(np.float32) / max_value * 255, 0, 255).astype(np.uint8)
    else:
        preview = np.clip(array * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(preview)

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from filmcut.models import CropBox, FilmFrame, FilmWarning


@dataclass(frozen=True)
class DetectionConfig:
    expected_strips: int = 2
    start_index: int = 1
    min_frame_height: int = 400
    margin: int = 20
    strip_threshold: float = 0.08
    separator_threshold: float = 0.12
    source_width: int | None = None
    source_height: int | None = None


@dataclass(frozen=True)
class DetectionResult:
    frames: list[FilmFrame]
    warnings: list[FilmWarning]


def detect_frames(preview: np.ndarray, scale: float, config: DetectionConfig) -> DetectionResult:
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("Scale must be positive")

    gray = _normalize_gray(preview)
    strips = _find_runs(_column_signal(gray) > config.strip_threshold, min_length=max(8, gray.shape[1] // 30))
    original_width, original_height = _original_bounds(gray.shape[1], gray.shape[0], scale, config)
    warnings: list[FilmWarning] = []
    if len(strips) != config.expected_strips:
        warnings.append(
            FilmWarning(
                code="strip_count_mismatch",
                message=f"Detected {len(strips)} strips, expected {config.expected_strips}",
            )
        )

    frames: list[FilmFrame] = []
    next_index = config.start_index
    preview_margin = _preview_margin(config.margin, scale)
    for strip_index, (left, right) in enumerate(strips):
        strip_gray = gray[:, left:right]
        row_signal = _row_signal(strip_gray)
        active = row_signal >= max(config.separator_threshold, float(np.percentile(row_signal, 35)))
        row_runs = _find_runs(active, min_length=max(5, int(config.min_frame_height * scale)))
        for top, bottom in row_runs:
            preview_box = _bounded_box(
                left - preview_margin,
                top - preview_margin,
                right + preview_margin,
                bottom + preview_margin,
                gray.shape[1],
                gray.shape[0],
            )
            original_detection_box = _preview_box_to_original(
                CropBox(left=left, top=top, right=right, bottom=bottom),
                original_width / gray.shape[1],
                original_height / gray.shape[0],
            )
            original_box, clipped = _expand_original_box(
                original_detection_box,
                config.margin,
                original_width,
                original_height,
            )
            if clipped:
                warnings.append(
                    FilmWarning(
                        code="crop_clipped",
                        message=f"Frame {next_index} crop clipped to image bounds",
                        frame_index=next_index,
                    )
                )
            confidence = _confidence(row_signal, top, bottom)
            frames.append(
                FilmFrame(
                    index=next_index,
                    strip_index=strip_index,
                    crop=original_box,
                    preview_crop=preview_box,
                    confidence=confidence,
                    negative_name=f"{next_index:04d}_neg.tiff",
                    positive_name=f"{next_index:04d}.tiff",
                )
            )
            next_index += 1

    return DetectionResult(frames=frames, warnings=warnings)


def _normalize_gray(image: np.ndarray) -> np.ndarray:
    if image.ndim == 3:
        gray = image.astype(np.float32).mean(axis=2)
    else:
        gray = image.astype(np.float32)
    high = float(np.percentile(gray, 99))
    if high <= 0:
        return np.zeros_like(gray, dtype=np.float32)
    return np.clip(gray / high, 0, 1)


def _column_signal(gray: np.ndarray) -> np.ndarray:
    return gray.mean(axis=0)


def _row_signal(gray: np.ndarray) -> np.ndarray:
    brightness = gray.mean(axis=1)
    gradient = np.abs(np.gradient(brightness))
    if gradient.max() > 0:
        gradient = gradient / gradient.max()
    return np.maximum(brightness, gradient)


def _find_runs(mask: np.ndarray, min_length: int) -> list[tuple[int, int]]:
    runs: list[tuple[int, int]] = []
    start: int | None = None
    for index, value in enumerate(mask.tolist() + [False]):
        if value and start is None:
            start = index
        elif not value and start is not None:
            if index - start >= min_length:
                runs.append((start, index))
            start = None
    return runs


def _bounded_box(left: int, top: int, right: int, bottom: int, width: int, height: int) -> CropBox:
    return CropBox(
        left=max(0, left),
        top=max(0, top),
        right=min(width, right),
        bottom=min(height, bottom),
    )


def _preview_margin(margin: int, scale: float) -> int:
    if margin <= 0:
        return 0
    return max(1, round(margin * scale))


def _preview_box_to_original(box: CropBox, x_ratio: float, y_ratio: float) -> CropBox:
    return CropBox(
        left=math.floor(box.left * x_ratio),
        top=math.floor(box.top * y_ratio),
        right=math.ceil(box.right * x_ratio),
        bottom=math.ceil(box.bottom * y_ratio),
    )


def _original_bounds(preview_width: int, preview_height: int, scale: float, config: DetectionConfig) -> tuple[int, int]:
    if (config.source_width is not None and config.source_width <= 0) or (
        config.source_height is not None and config.source_height <= 0
    ):
        raise ValueError("Source dimensions must be positive")

    return (
        config.source_width if config.source_width is not None else round(preview_width / scale),
        config.source_height if config.source_height is not None else round(preview_height / scale),
    )


def _expand_original_box(box: CropBox, margin: int, width: int, height: int) -> tuple[CropBox, bool]:
    original_margin = max(0, margin)
    unclipped = CropBox(
        left=box.left - original_margin,
        top=box.top - original_margin,
        right=box.right + original_margin,
        bottom=box.bottom + original_margin,
    )
    clipped = _bounded_box(unclipped.left, unclipped.top, unclipped.right, unclipped.bottom, width, height)
    if clipped.width <= 0 or clipped.height <= 0:
        raise ValueError("Crop is outside source bounds")
    return clipped, clipped != unclipped


def _confidence(signal: np.ndarray, top: int, bottom: int) -> float:
    body = float(np.mean(signal[top:bottom])) if bottom > top else 0.0
    return round(float(np.clip(body, 0, 1)), 3)

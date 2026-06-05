from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class CropBox:
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top


@dataclass(frozen=True)
class DetectionParams:
    expected_strips: int
    start_index: int
    min_frame_height: int
    margin: int
    strip_threshold: float = 0.08
    separator_threshold: float = 0.12
    preview_max_size: int = 1800


@dataclass(frozen=True)
class FilmWarning:
    code: str
    message: str
    frame_index: int | None = None


@dataclass(frozen=True)
class FilmFrame:
    index: int
    strip_index: int
    crop: CropBox
    preview_crop: CropBox
    confidence: float
    negative_name: str
    positive_name: str


@dataclass(frozen=True)
class FilmManifest:
    source_path: str
    source_width: int
    source_height: int
    bit_depth: int
    preview_path: str
    params: DetectionParams
    warnings: list[FilmWarning]
    frames: list[FilmFrame]

    def to_dict(self) -> dict:
        return asdict(self)

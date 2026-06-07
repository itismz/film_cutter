from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import tifffile

from filmcut.imaging import TiffMetadata, crop_tiff, read_tiff_metadata, write_positive_tiff
from filmcut.manifest import load_manifest
from filmcut.models import CropBox, FilmFrame, FilmManifest


class ExportError(RuntimeError):
    pass


@dataclass(frozen=True)
class ExportOptions:
    source: Path
    frames: Path
    out_dir: Path


def export_frames(options: ExportOptions) -> list[Path]:
    manifest = _load_export_manifest(options.frames)
    metadata = _read_export_metadata(options.source)
    _validate_manifest_source(options, manifest, metadata)
    _validate_source_dtype(options.source)
    targets = _plan_output_targets(options.out_dir, manifest.frames)
    _validate_frame_crops(manifest.frames, width=metadata.width, height=metadata.height)

    options.out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for frame, (negative_path, positive_path) in zip(manifest.frames, targets, strict=True):
        crop_tiff(options.source, frame.crop, negative_path)
        write_positive_tiff(options.source, frame.crop, positive_path)
        written.extend([negative_path, positive_path])
    return written


def _load_export_manifest(path: Path) -> FilmManifest:
    try:
        return load_manifest(path)
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ExportError(f"Invalid frame manifest: {path}") from error


def _read_export_metadata(source: Path) -> TiffMetadata:
    try:
        return read_tiff_metadata(source)
    except (OSError, ValueError, tifffile.TiffFileError) as error:
        raise ExportError(f"Cannot read source TIFF: {source}") from error


def _validate_manifest_source(options: ExportOptions, manifest: FilmManifest, metadata: TiffMetadata) -> None:
    if (
        metadata.width != manifest.source_width
        or metadata.height != manifest.source_height
        or metadata.bit_depth != manifest.bit_depth
    ):
        raise ExportError(
            "Source metadata mismatch: "
            f"source is {metadata.width}x{metadata.height} {metadata.bit_depth}-bit, "
            f"manifest expects {manifest.source_width}x{manifest.source_height} {manifest.bit_depth}-bit"
        )

    source_path = options.source.resolve(strict=True)
    try:
        manifest_source_path = Path(manifest.source_path).resolve(strict=True)
    except OSError as error:
        raise ExportError(f"Source path mismatch: manifest source path cannot be resolved: {manifest.source_path}") from error
    if source_path != manifest_source_path:
        raise ExportError(f"Source path mismatch: {source_path} does not match {manifest_source_path}")


def _plan_output_targets(out_dir: Path, frames: list[FilmFrame]) -> list[tuple[Path, Path]]:
    resolved_out_dir = out_dir.resolve(strict=False)
    seen: set[str] = set()
    targets: list[tuple[Path, Path]] = []
    all_targets: list[Path] = []
    for frame in frames:
        negative_path = _validated_output_path(out_dir, resolved_out_dir, frame.negative_name)
        positive_path = _validated_output_path(out_dir, resolved_out_dir, frame.positive_name)
        for target in (negative_path, positive_path):
            resolved_target = target.resolve(strict=False)
            target_key = str(resolved_target).casefold()
            if target_key in seen:
                raise ExportError(f"Duplicate output target: {target.name}")
            seen.add(target_key)
            all_targets.append(target)
        targets.append((negative_path, positive_path))
    for target in all_targets:
        if target.exists() or target.is_symlink():
            raise ExportError(f"Output target already exists: {target.name}")
    return targets


def _validated_output_path(out_dir: Path, resolved_out_dir: Path, name: str) -> Path:
    if not isinstance(name, str):
        raise ExportError(f"Invalid output filename: {name}")
    if not name.strip() or Path(name).is_absolute() or Path(name).name != name or "/" in name or "\\" in name:
        raise ExportError(f"Invalid output filename: {name}")

    target = out_dir / name
    resolved_target = target.resolve(strict=False)
    try:
        resolved_target.relative_to(resolved_out_dir)
    except ValueError as error:
        raise ExportError(f"Output target escapes output directory: {name}") from error
    return target


def _validate_source_dtype(source: Path) -> None:
    with tifffile.TiffFile(source) as tif:
        dtype = tif.pages[0].dtype
    if not np.issubdtype(dtype, np.unsignedinteger):
        raise ExportError(f"Source TIFF data must be unsigned integer for positive conversion; got {dtype}")


def _validate_frame_crops(frames: list[FilmFrame], *, width: int, height: int) -> None:
    for frame in frames:
        _validate_crop(frame.index, frame.crop, width=width, height=height)


def _validate_crop(index: int, crop: CropBox, *, width: int, height: int) -> None:
    for coordinate in ("left", "top", "right", "bottom"):
        value = getattr(crop, coordinate)
        if type(value) is not int:
            raise ExportError(f"Invalid crop coordinate for frame {index:04d}: {coordinate}={value!r}")
    if crop.width <= 0 or crop.height <= 0:
        raise ExportError(f"Invalid crop for frame {index:04d}: {crop}")
    if crop.left < 0 or crop.top < 0 or crop.right > width or crop.bottom > height:
        raise ExportError(f"Crop for frame {index:04d} is outside source bounds: {crop}")

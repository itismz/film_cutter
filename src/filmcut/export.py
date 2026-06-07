from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from filmcut.imaging import crop_tiff, write_positive_tiff
from filmcut.manifest import load_manifest


@dataclass(frozen=True)
class ExportOptions:
    source: Path
    frames: Path
    out_dir: Path


def export_frames(options: ExportOptions) -> list[Path]:
    manifest = load_manifest(options.frames)
    options.out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for frame in manifest.frames:
        if frame.crop.width <= 0 or frame.crop.height <= 0:
            print(f"Skipping frame {frame.index:04d}: invalid crop {frame.crop}")
            continue
        negative_path = options.out_dir / frame.negative_name
        positive_path = options.out_dir / frame.positive_name
        crop_tiff(options.source, frame.crop, negative_path)
        write_positive_tiff(options.source, frame.crop, positive_path)
        written.extend([negative_path, positive_path])
    return written

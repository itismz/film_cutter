from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from filmcut.detection import DetectionConfig, detect_frames
from filmcut.imaging import draw_overlay, read_preview_array, read_tiff_metadata, save_preview_png
from filmcut.manifest import save_manifest
from filmcut.models import DetectionParams, FilmManifest


class AnalyzeError(RuntimeError):
    pass


@dataclass(frozen=True)
class AnalyzeOptions:
    source: Path
    out_dir: Path
    expected_strips: int
    start_index: int
    min_frame_height: int
    margin: int
    strip_threshold: float
    separator_threshold: float
    preview_max_size: int


def analyze_source(options: AnalyzeOptions) -> Path:
    options.out_dir.mkdir(parents=True, exist_ok=True)
    metadata = read_tiff_metadata(options.source)
    preview, scale = read_preview_array(options.source, options.preview_max_size)
    preview_path = options.out_dir / "preview.png"
    overlay_path = options.out_dir / "overlay.png"
    manifest_path = options.out_dir / "frames.json"
    save_preview_png(preview, preview_path)

    params = DetectionParams(
        expected_strips=options.expected_strips,
        start_index=options.start_index,
        min_frame_height=options.min_frame_height,
        margin=options.margin,
        strip_threshold=options.strip_threshold,
        separator_threshold=options.separator_threshold,
        preview_max_size=options.preview_max_size,
    )
    result = detect_frames(
        preview,
        scale=scale,
        config=DetectionConfig(
            expected_strips=options.expected_strips,
            start_index=options.start_index,
            min_frame_height=options.min_frame_height,
            margin=options.margin,
            strip_threshold=options.strip_threshold,
            separator_threshold=options.separator_threshold,
            source_width=metadata.width,
            source_height=metadata.height,
        ),
    )
    if not result.frames:
        manifest_path.unlink(missing_ok=True)
        overlay_path.unlink(missing_ok=True)
        raise AnalyzeError("No usable frames detected")

    draw_overlay(preview, result.frames, overlay_path)
    manifest = FilmManifest(
        source_path=str(options.source),
        source_width=metadata.width,
        source_height=metadata.height,
        bit_depth=metadata.bit_depth,
        preview_path=str(preview_path),
        params=params,
        warnings=result.warnings,
        frames=result.frames,
    )
    save_manifest(manifest, manifest_path)
    return manifest_path

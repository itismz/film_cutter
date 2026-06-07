from __future__ import annotations

import html
from pathlib import Path

from filmcut.manifest import load_manifest
from filmcut.models import FilmManifest


class PreviewError(RuntimeError):
    pass


def build_preview_html(manifest: FilmManifest, image_src: str) -> str:
    frame_rows = "\n".join(
        f"<tr><td>{frame.index:04d}</td><td>{frame.strip_index}</td>"
        f"<td>{frame.confidence:.3f}</td><td>{html.escape(frame.negative_name)}</td>"
        f"<td>{html.escape(frame.positive_name)}</td></tr>"
        for frame in manifest.frames
    )
    warning_items = "\n".join(
        f"<li>{html.escape(warning.code)}: {html.escape(warning.message)}</li>"
        for warning in manifest.warnings
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Film Cutter Preview</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; margin: 24px; background: #111; color: #eee; }}
    img {{ max-width: 100%; height: auto; border: 1px solid #444; }}
    table {{ border-collapse: collapse; margin-top: 20px; width: 100%; }}
    th, td {{ border-bottom: 1px solid #333; padding: 8px; text-align: left; }}
    .warnings {{ color: #ffd166; }}
  </style>
</head>
<body>
  <h1>Film Cutter Preview</h1>
  <p>Source: {html.escape(manifest.source_path)}</p>
  <img src="{html.escape(image_src)}" alt="Detected film frame overlay">
  <section class="warnings"><h2>Warnings</h2><ul>{warning_items}</ul></section>
  <table>
    <thead><tr><th>Frame</th><th>Strip</th><th>confidence</th><th>Negative</th><th>Positive</th></tr></thead>
    <tbody>{frame_rows}</tbody>
  </table>
</body>
</html>
"""


def write_preview_html(frames_path: str | Path) -> Path:
    manifest_path = Path(frames_path)
    manifest = _load_preview_manifest(manifest_path)
    image_src = "overlay.png"
    html_path = manifest_path.parent / "preview.html"
    try:
        html_path.write_text(build_preview_html(manifest, image_src=image_src), encoding="utf-8")
    except OSError as error:
        raise PreviewError(f"Cannot write preview HTML: {html_path}") from error
    return html_path


def _load_preview_manifest(path: Path) -> FilmManifest:
    try:
        return load_manifest(path)
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise PreviewError(f"Invalid frame manifest: {path}") from error

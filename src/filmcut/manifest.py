from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from filmcut.models import CropBox, DetectionParams, FilmFrame, FilmManifest, FilmWarning


def save_manifest(manifest: FilmManifest, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest.to_dict(), indent=2), encoding="utf-8")


def load_manifest(path: str | Path) -> FilmManifest:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return manifest_from_dict(data)


def manifest_from_dict(data: dict[str, Any]) -> FilmManifest:
    return FilmManifest(
        source_path=data["source_path"],
        source_width=int(data["source_width"]),
        source_height=int(data["source_height"]),
        bit_depth=int(data["bit_depth"]),
        preview_path=data["preview_path"],
        params=DetectionParams(**data["params"]),
        warnings=[FilmWarning(**item) for item in data["warnings"]],
        frames=[
            FilmFrame(
                index=int(item["index"]),
                strip_index=int(item["strip_index"]),
                crop=CropBox(**item["crop"]),
                preview_crop=CropBox(**item["preview_crop"]),
                confidence=float(item["confidence"]),
                negative_name=item["negative_name"],
                positive_name=item["positive_name"],
            )
            for item in data["frames"]
        ],
    )

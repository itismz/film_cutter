# Film Cutter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI tool that analyzes long-strip TIFF film scans, previews detected frame boxes, and exports paired negative/positive TIFF frame files.

**Architecture:** The project is a small Python package with focused modules: CLI dispatch, manifest models, TIFF/image operations, strip/frame detection, analyze/export workflows, and preview HTML generation. Detection works on downsampled arrays and export crops from the original image one frame at a time.

**Tech Stack:** Python 3.11+, `numpy`, `tifffile`, `Pillow`, `pytest`, standard-library `argparse`, `json`, and `http.server`.

---

## File Structure

- Create `pyproject.toml`: package metadata, console script, dependencies, pytest config.
- Create `src/filmcut/__init__.py`: package version.
- Create `src/filmcut/cli.py`: command parser and dispatch for `analyze`, `preview`, `export`.
- Create `src/filmcut/models.py`: dataclasses for crop boxes, frames, warnings, and manifest.
- Create `src/filmcut/manifest.py`: JSON read/write for `frames.json`.
- Create `src/filmcut/imaging.py`: TIFF metadata, preview creation, crop export, positive conversion, overlay drawing.
- Create `src/filmcut/detection.py`: strip and frame detection on downsampled arrays.
- Create `src/filmcut/analyze.py`: analyze command workflow.
- Create `src/filmcut/export.py`: export command workflow.
- Create `src/filmcut/preview.py`: static preview HTML and optional local server.
- Create `tests/fixtures.py`: synthetic image builders.
- Create `tests/test_cli.py`: CLI parser behavior.
- Create `tests/test_manifest.py`: manifest serialization.
- Create `tests/test_imaging.py`: positive conversion and TIFF crop behavior.
- Create `tests/test_detection.py`: synthetic strip/frame detection.
- Create `tests/test_analyze.py`: analyze workflow on synthetic TIFF.
- Create `tests/test_export.py`: paired export workflow.
- Create `tests/test_preview.py`: preview HTML generation.
- Modify `README.md`: document install and commands.

---

### Task 1: Project Scaffolding And CLI Skeleton

**Files:**
- Create: `pyproject.toml`
- Create: `src/filmcut/__init__.py`
- Create: `src/filmcut/cli.py`
- Create: `tests/test_cli.py`

- [ ] **Step 1: Write failing CLI tests**

Create `tests/test_cli.py`:

```python
import pytest

from filmcut.cli import build_parser


def test_analyze_parser_accepts_required_arguments():
    args = build_parser().parse_args(["analyze", "001.tiff", "--out", "runs/001"])
    assert args.command == "analyze"
    assert args.source == "001.tiff"
    assert args.out == "runs/001"
    assert args.expected_strips == 2
    assert args.start_index == 1


def test_export_parser_accepts_required_arguments():
    args = build_parser().parse_args(
        ["export", "001.tiff", "--frames", "runs/001/frames.json", "--out", "output"]
    )
    assert args.command == "export"
    assert args.source == "001.tiff"
    assert args.frames == "runs/001/frames.json"
    assert args.out == "output"


def test_preview_parser_accepts_manifest_path():
    args = build_parser().parse_args(["preview", "runs/001/frames.json", "--no-open"])
    assert args.command == "preview"
    assert args.frames == "runs/001/frames.json"
    assert args.no_open is True


def test_parser_rejects_missing_command():
    with pytest.raises(SystemExit):
        build_parser().parse_args([])
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
pytest tests/test_cli.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'filmcut'`.

- [ ] **Step 3: Add package metadata**

Create `pyproject.toml`:

```toml
[build-system]
requires = ["setuptools>=69", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "film-cutter"
version = "0.1.0"
description = "Split scanned long-strip film into individual frame files."
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
  "numpy>=1.26",
  "Pillow>=10.0",
  "tifffile>=2024.2.12",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.0",
]

[project.scripts]
filmcut = "filmcut.cli:main"

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

- [ ] **Step 4: Add package version**

Create `src/filmcut/__init__.py`:

```python
__version__ = "0.1.0"
```

- [ ] **Step 5: Add CLI parser skeleton**

Create `src/filmcut/cli.py`:

```python
from __future__ import annotations

import argparse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="filmcut")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze = subparsers.add_parser("analyze", help="Detect strips and frames.")
    analyze.add_argument("source")
    analyze.add_argument("--out", required=True)
    analyze.add_argument("--expected-strips", type=int, default=2)
    analyze.add_argument("--start-index", type=int, default=1)
    analyze.add_argument("--min-frame-height", type=int, default=400)
    analyze.add_argument("--margin", type=int, default=20)
    analyze.add_argument("--strip-threshold", type=float, default=0.08)
    analyze.add_argument("--separator-threshold", type=float, default=0.12)
    analyze.add_argument("--preview-max-size", type=int, default=1800)

    preview = subparsers.add_parser("preview", help="Generate or serve detection preview.")
    preview.add_argument("frames")
    preview.add_argument("--host", default="127.0.0.1")
    preview.add_argument("--port", type=int, default=0)
    preview.add_argument("--no-open", action="store_true")

    export = subparsers.add_parser("export", help="Export paired negative and positive crops.")
    export.add_argument("source")
    export.add_argument("--frames", required=True)
    export.add_argument("--out", required=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    parser.error(f"Command is not implemented yet: {args.command}")
    return 2
```

- [ ] **Step 6: Run CLI tests**

Run:

```bash
pytest tests/test_cli.py -v
```

Expected: PASS.

- [ ] **Step 7: Commit scaffolding**

Run:

```bash
git add pyproject.toml src/filmcut/__init__.py src/filmcut/cli.py tests/test_cli.py
git commit -m "feat: add CLI scaffold"
```

Expected: commit succeeds.

---

### Task 2: Manifest Models And JSON Round Trip

**Files:**
- Create: `src/filmcut/models.py`
- Create: `src/filmcut/manifest.py`
- Create: `tests/test_manifest.py`

- [ ] **Step 1: Write failing manifest tests**

Create `tests/test_manifest.py`:

```python
from pathlib import Path

from filmcut.manifest import load_manifest, save_manifest
from filmcut.models import CropBox, DetectionParams, FilmFrame, FilmManifest, FilmWarning


def sample_manifest() -> FilmManifest:
    return FilmManifest(
        source_path="001.tiff",
        source_width=5995,
        source_height=22362,
        bit_depth=16,
        preview_path="runs/001/preview.png",
        params=DetectionParams(expected_strips=2, start_index=1, min_frame_height=400, margin=20),
        warnings=[FilmWarning(code="low_confidence", message="Frame 1 has weak separator", frame_index=1)],
        frames=[
            FilmFrame(
                index=1,
                strip_index=0,
                crop=CropBox(left=10, top=20, right=110, bottom=220),
                preview_crop=CropBox(left=1, top=2, right=11, bottom=22),
                confidence=0.87,
                negative_name="0001_neg.tiff",
                positive_name="0001.tiff",
            )
        ],
    )


def test_manifest_json_round_trip(tmp_path: Path):
    path = tmp_path / "frames.json"
    original = sample_manifest()

    save_manifest(original, path)
    loaded = load_manifest(path)

    assert loaded == original
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
pytest tests/test_manifest.py -v
```

Expected: FAIL with missing `filmcut.manifest` or `filmcut.models`.

- [ ] **Step 3: Add manifest models**

Create `src/filmcut/models.py`:

```python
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
```

- [ ] **Step 4: Add JSON read/write helpers**

Create `src/filmcut/manifest.py`:

```python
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
```

- [ ] **Step 5: Run manifest tests**

Run:

```bash
pytest tests/test_manifest.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit manifest support**

Run:

```bash
git add src/filmcut/models.py src/filmcut/manifest.py tests/test_manifest.py
git commit -m "feat: add frame manifest models"
```

Expected: commit succeeds.

---

### Task 3: Imaging Utilities

**Files:**
- Create: `src/filmcut/imaging.py`
- Create: `tests/test_imaging.py`

- [ ] **Step 1: Write failing imaging tests**

Create `tests/test_imaging.py`:

```python
from pathlib import Path

import numpy as np
import tifffile

from filmcut.imaging import convert_negative_to_positive, crop_tiff, read_tiff_metadata
from filmcut.models import CropBox


def test_convert_negative_to_positive_inverts_and_stretches_uint16():
    crop = np.array([[[0, 1000, 65535], [65535, 1000, 0]]], dtype=np.uint16)
    positive = convert_negative_to_positive(crop)

    assert positive.dtype == np.uint16
    assert positive.shape == crop.shape
    assert positive[0, 0, 0] > positive[0, 1, 0]


def test_read_tiff_metadata_reports_shape_and_bit_depth(tmp_path: Path):
    path = tmp_path / "sample.tiff"
    tifffile.imwrite(path, np.zeros((12, 10, 3), dtype=np.uint16))

    metadata = read_tiff_metadata(path)

    assert metadata.width == 10
    assert metadata.height == 12
    assert metadata.bit_depth == 16


def test_crop_tiff_writes_requested_region(tmp_path: Path):
    source = tmp_path / "source.tiff"
    target = tmp_path / "crop.tiff"
    image = np.arange(8 * 10 * 3, dtype=np.uint16).reshape((8, 10, 3))
    tifffile.imwrite(source, image)

    crop_tiff(source, CropBox(left=2, top=1, right=7, bottom=5), target)
    written = tifffile.imread(target)

    assert written.shape == (4, 5, 3)
    np.testing.assert_array_equal(written, image[1:5, 2:7])
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
pytest tests/test_imaging.py -v
```

Expected: FAIL with missing `filmcut.imaging`.

- [ ] **Step 3: Add imaging utilities**

Create `src/filmcut/imaging.py`:

```python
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
        height, width = page.shape[:2]
        dtype = page.dtype
    return TiffMetadata(width=width, height=height, bit_depth=np.dtype(dtype).itemsize * 8)


def read_preview_array(path: str | Path, max_size: int) -> tuple[np.ndarray, float]:
    image = tifffile.imread(path)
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
    image = tifffile.imread(source)
    crop = image[box.top:box.bottom, box.left:box.right]
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    tifffile.imwrite(target, crop)


def write_positive_tiff(source: str | Path, box: CropBox, target: str | Path) -> None:
    image = tifffile.imread(source)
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


def _to_preview_pil(array: np.ndarray) -> Image.Image:
    if array.dtype == np.uint8:
        preview = array
    elif np.issubdtype(array.dtype, np.integer):
        max_value = np.iinfo(array.dtype).max
        preview = np.clip(array.astype(np.float32) / max_value * 255, 0, 255).astype(np.uint8)
    else:
        preview = np.clip(array * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(preview)
```

- [ ] **Step 4: Run imaging tests**

Run:

```bash
pytest tests/test_imaging.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit imaging utilities**

Run:

```bash
git add src/filmcut/imaging.py tests/test_imaging.py
git commit -m "feat: add TIFF imaging utilities"
```

Expected: commit succeeds.

---

### Task 4: Synthetic Fixtures And Detector

**Files:**
- Create: `tests/fixtures.py`
- Create: `src/filmcut/detection.py`
- Create: `tests/test_detection.py`

- [ ] **Step 1: Write synthetic fixture helper**

Create `tests/fixtures.py`:

```python
from __future__ import annotations

import numpy as np


def make_two_strip_negative_scan() -> np.ndarray:
    image = np.zeros((240, 180, 3), dtype=np.uint16)
    strips = [(10, 70), (100, 160)]
    frame_tops = [10, 75, 150]
    frame_height = 50
    values = [12000, 32000, 52000]
    for strip_index, (left, right) in enumerate(strips):
        image[:, left:right] = 5000
        for frame_index, top in enumerate(frame_tops):
            bottom = top + frame_height
            value = values[(strip_index + frame_index) % len(values)]
            image[top:bottom, left + 3:right - 3] = value
            image[top:bottom, left + 3:right - 3, 1] = min(value + 3000, 65535)
    return image
```

- [ ] **Step 2: Write failing detector tests**

Create `tests/test_detection.py`:

```python
from filmcut.detection import DetectionConfig, detect_frames
from tests.fixtures import make_two_strip_negative_scan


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


def test_detect_frames_warns_when_expected_strip_count_differs():
    image = make_two_strip_negative_scan()
    result = detect_frames(
        image,
        scale=1.0,
        config=DetectionConfig(expected_strips=3, start_index=1, min_frame_height=35, margin=2),
    )

    assert any(warning.code == "strip_count_mismatch" for warning in result.warnings)
```

- [ ] **Step 3: Run tests to verify they fail**

Run:

```bash
pytest tests/test_detection.py -v
```

Expected: FAIL with missing `filmcut.detection`.

- [ ] **Step 4: Add detector**

Create `src/filmcut/detection.py`:

```python
from __future__ import annotations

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


@dataclass(frozen=True)
class DetectionResult:
    frames: list[FilmFrame]
    warnings: list[FilmWarning]


def detect_frames(preview: np.ndarray, scale: float, config: DetectionConfig) -> DetectionResult:
    gray = _normalize_gray(preview)
    strips = _find_runs(_column_signal(gray) > config.strip_threshold, min_length=max(8, gray.shape[1] // 30))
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
    for strip_index, (left, right) in enumerate(strips):
        strip_gray = gray[:, left:right]
        row_signal = _row_signal(strip_gray)
        active = row_signal > max(config.separator_threshold, float(np.percentile(row_signal, 35)))
        row_runs = _find_runs(active, min_length=max(5, int(config.min_frame_height * scale)))
        for top, bottom in row_runs:
            preview_box = _bounded_box(
                left - config.margin,
                top - config.margin,
                right + config.margin,
                bottom + config.margin,
                gray.shape[1],
                gray.shape[0],
            )
            original_box = _scale_box(preview_box, scale)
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


def _scale_box(box: CropBox, scale: float) -> CropBox:
    if scale <= 0:
        raise ValueError("Scale must be positive")
    return CropBox(
        left=round(box.left / scale),
        top=round(box.top / scale),
        right=round(box.right / scale),
        bottom=round(box.bottom / scale),
    )


def _confidence(signal: np.ndarray, top: int, bottom: int) -> float:
    body = float(np.mean(signal[top:bottom])) if bottom > top else 0.0
    return round(float(np.clip(body, 0, 1)), 3)
```

- [ ] **Step 5: Run detector tests**

Run:

```bash
pytest tests/test_detection.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit detector**

Run:

```bash
git add tests/fixtures.py src/filmcut/detection.py tests/test_detection.py
git commit -m "feat: detect strips and frames"
```

Expected: commit succeeds.

---

### Task 5: Analyze Workflow

**Files:**
- Create: `src/filmcut/analyze.py`
- Create: `tests/test_analyze.py`
- Modify: `src/filmcut/cli.py`

- [ ] **Step 1: Write failing analyze workflow test**

Create `tests/test_analyze.py`:

```python
from pathlib import Path

import tifffile

from filmcut.analyze import AnalyzeOptions, analyze_source
from filmcut.manifest import load_manifest
from tests.fixtures import make_two_strip_negative_scan


def test_analyze_source_writes_manifest_and_overlay(tmp_path: Path):
    source = tmp_path / "scan.tiff"
    out_dir = tmp_path / "runs" / "scan"
    tifffile.imwrite(source, make_two_strip_negative_scan())

    manifest_path = analyze_source(
        AnalyzeOptions(
            source=source,
            out_dir=out_dir,
            expected_strips=2,
            start_index=1,
            min_frame_height=35,
            margin=2,
            strip_threshold=0.08,
            separator_threshold=0.12,
            preview_max_size=240,
        )
    )

    manifest = load_manifest(manifest_path)
    assert manifest.source_path == str(source)
    assert len(manifest.frames) == 6
    assert (out_dir / "preview.png").exists()
    assert (out_dir / "overlay.png").exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
pytest tests/test_analyze.py -v
```

Expected: FAIL with missing `filmcut.analyze`.

- [ ] **Step 3: Add analyze workflow**

Create `src/filmcut/analyze.py`:

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from filmcut.detection import DetectionConfig, detect_frames
from filmcut.imaging import draw_overlay, read_preview_array, read_tiff_metadata, save_preview_png
from filmcut.manifest import save_manifest
from filmcut.models import DetectionParams, FilmManifest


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
        ),
    )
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
    manifest_path = options.out_dir / "frames.json"
    save_manifest(manifest, manifest_path)
    return manifest_path
```

- [ ] **Step 4: Wire analyze CLI**

Modify `src/filmcut/cli.py` so `main()` becomes:

```python
def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "analyze":
        from pathlib import Path

        from filmcut.analyze import AnalyzeOptions, analyze_source

        manifest_path = analyze_source(
            AnalyzeOptions(
                source=Path(args.source),
                out_dir=Path(args.out),
                expected_strips=args.expected_strips,
                start_index=args.start_index,
                min_frame_height=args.min_frame_height,
                margin=args.margin,
                strip_threshold=args.strip_threshold,
                separator_threshold=args.separator_threshold,
                preview_max_size=args.preview_max_size,
            )
        )
        print(f"Wrote {manifest_path}")
        return 0
    parser.error(f"Command is not implemented yet: {args.command}")
    return 2
```

- [ ] **Step 5: Run analyze tests and existing tests**

Run:

```bash
pytest tests/test_analyze.py tests/test_cli.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit analyze workflow**

Run:

```bash
git add src/filmcut/analyze.py src/filmcut/cli.py tests/test_analyze.py
git commit -m "feat: add analyze workflow"
```

Expected: commit succeeds.

---

### Task 6: Export Workflow

**Files:**
- Create: `src/filmcut/export.py`
- Create: `tests/test_export.py`
- Modify: `src/filmcut/cli.py`

- [ ] **Step 1: Write failing export workflow test**

Create `tests/test_export.py`:

```python
from pathlib import Path

import tifffile

from filmcut.analyze import AnalyzeOptions, analyze_source
from filmcut.export import ExportOptions, export_frames
from tests.fixtures import make_two_strip_negative_scan


def test_export_frames_writes_negative_and_positive_pairs(tmp_path: Path):
    source = tmp_path / "scan.tiff"
    run_dir = tmp_path / "runs" / "scan"
    out_dir = tmp_path / "output"
    tifffile.imwrite(source, make_two_strip_negative_scan())
    manifest_path = analyze_source(
        AnalyzeOptions(
            source=source,
            out_dir=run_dir,
            expected_strips=2,
            start_index=1,
            min_frame_height=35,
            margin=2,
            strip_threshold=0.08,
            separator_threshold=0.12,
            preview_max_size=240,
        )
    )

    written = export_frames(ExportOptions(source=source, frames=manifest_path, out_dir=out_dir))

    assert out_dir.joinpath("0001_neg.tiff").exists()
    assert out_dir.joinpath("0001.tiff").exists()
    assert "0001_neg.tiff" in [path.name for path in written]
    assert "0001.tiff" in [path.name for path in written]
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
pytest tests/test_export.py -v
```

Expected: FAIL with missing `filmcut.export`.

- [ ] **Step 3: Add export workflow**

Create `src/filmcut/export.py`:

```python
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
```

- [ ] **Step 4: Wire export CLI**

Modify the `main()` function in `src/filmcut/cli.py` to handle export before the final `parser.error`:

```python
    if args.command == "export":
        from pathlib import Path

        from filmcut.export import ExportOptions, export_frames

        written = export_frames(
            ExportOptions(source=Path(args.source), frames=Path(args.frames), out_dir=Path(args.out))
        )
        print(f"Wrote {len(written)} files to {args.out}")
        return 0
```

- [ ] **Step 5: Run export tests and full test suite**

Run:

```bash
pytest -v
```

Expected: PASS.

- [ ] **Step 6: Commit export workflow**

Run:

```bash
git add src/filmcut/export.py src/filmcut/cli.py tests/test_export.py
git commit -m "feat: export paired film frames"
```

Expected: commit succeeds.

---

### Task 7: Preview HTML Workflow

**Files:**
- Create: `src/filmcut/preview.py`
- Create: `tests/test_preview.py`
- Modify: `src/filmcut/cli.py`

- [ ] **Step 1: Write failing preview tests**

Create `tests/test_preview.py`:

```python
from pathlib import Path

from filmcut.manifest import save_manifest
from filmcut.models import CropBox, DetectionParams, FilmFrame, FilmManifest
from filmcut.preview import build_preview_html, write_preview_html


def sample_manifest() -> FilmManifest:
    return FilmManifest(
        source_path="scan.tiff",
        source_width=100,
        source_height=200,
        bit_depth=16,
        preview_path="preview.png",
        params=DetectionParams(expected_strips=2, start_index=1, min_frame_height=35, margin=2),
        warnings=[],
        frames=[
            FilmFrame(
                index=1,
                strip_index=0,
                crop=CropBox(10, 20, 60, 80),
                preview_crop=CropBox(1, 2, 6, 8),
                confidence=0.9,
                negative_name="0001_neg.tiff",
                positive_name="0001.tiff",
            )
        ],
    )


def test_build_preview_html_includes_image_and_frame_table():
    html = build_preview_html(sample_manifest(), image_src="preview.png")

    assert "preview.png" in html
    assert "0001_neg.tiff" in html
    assert "confidence" in html


def test_write_preview_html_writes_file_next_to_manifest(tmp_path: Path):
    manifest_path = tmp_path / "frames.json"
    save_manifest(sample_manifest(), manifest_path)

    html_path = write_preview_html(manifest_path)

    assert html_path == tmp_path / "preview.html"
    assert html_path.exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
pytest tests/test_preview.py -v
```

Expected: FAIL with missing `filmcut.preview`.

- [ ] **Step 3: Add preview HTML generator**

Create `src/filmcut/preview.py`:

```python
from __future__ import annotations

import html
from pathlib import Path

from filmcut.manifest import load_manifest
from filmcut.models import FilmManifest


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
    manifest = load_manifest(manifest_path)
    image_src = Path(manifest.preview_path).name
    html_path = manifest_path.parent / "preview.html"
    html_path.write_text(build_preview_html(manifest, image_src=image_src), encoding="utf-8")
    return html_path
```

- [ ] **Step 4: Wire preview CLI**

Modify the `main()` function in `src/filmcut/cli.py` to handle preview before export or before the final `parser.error`:

```python
    if args.command == "preview":
        from pathlib import Path

        from filmcut.preview import write_preview_html

        html_path = write_preview_html(Path(args.frames))
        print(f"Wrote {html_path}")
        if not args.no_open:
            print("Open the preview file in a browser to inspect detected frames.")
        return 0
```

- [ ] **Step 5: Run preview tests and full suite**

Run:

```bash
pytest -v
```

Expected: PASS.

- [ ] **Step 6: Commit preview workflow**

Run:

```bash
git add src/filmcut/preview.py src/filmcut/cli.py tests/test_preview.py
git commit -m "feat: add frame preview HTML"
```

Expected: commit succeeds.

---

### Task 8: README, End-To-End Synthetic Verification, And Push

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Update README with install and usage**

Modify `README.md`:

```markdown
# Film Cutter

CLI-first tool for splitting scanned long-strip film into individual frame files.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Workflow

```bash
filmcut analyze 001.tiff --out runs/001
filmcut preview runs/001/frames.json
filmcut export 001.tiff --frames runs/001/frames.json --out output
```

The first version targets large TIFF scans like the provided sample: two vertical film strips on a dark background, exported as paired files such as `0001_neg.tiff` and `0001.tiff`.

Generated TIFF inputs and outputs are ignored by git.
```

- [ ] **Step 2: Run full automated tests**

Run:

```bash
pytest -v
```

Expected: PASS.

- [ ] **Step 3: Run CLI help smoke test**

Run:

```bash
python -m filmcut.cli --help
```

Expected: command prints usage containing `analyze`, `preview`, and `export`.

- [ ] **Step 4: Run synthetic end-to-end workflow manually**

Run a Python snippet from the repository root:

```bash
python - <<'PY'
from pathlib import Path
import tifffile
from tests.fixtures import make_two_strip_negative_scan

Path("scratch").mkdir(exist_ok=True)
tifffile.imwrite("scratch/synthetic.tiff", make_two_strip_negative_scan())
PY
filmcut analyze scratch/synthetic.tiff --out scratch/run --min-frame-height 35 --margin 2 --preview-max-size 240
filmcut preview scratch/run/frames.json --no-open
filmcut export scratch/synthetic.tiff --frames scratch/run/frames.json --out scratch/output
ls scratch/output
```

Expected: output includes `0001.tiff` and `0001_neg.tiff`.

- [ ] **Step 5: Commit docs and verification cleanup**

Run:

```bash
git add README.md
git commit -m "docs: document filmcut workflow"
```

Expected: commit succeeds.

- [ ] **Step 6: Push to GitHub**

Run:

```bash
git push
```

Expected: local commits are pushed to `origin/main`.

---

## Self-Review

- Spec coverage: Tasks cover CLI commands, manifest metadata, TIFF preview/crop handling, synthetic strip/frame detection, paired negative/positive export, preview inspection, warnings in manifest, and README usage.
- Scope check: The plan keeps drag editing, advanced color correction, and all-layout support outside the first version.
- Placeholder scan: No task uses open-ended implementation instructions; each task includes concrete files, commands, code, and expected outcomes.
- Type consistency: `CropBox`, `DetectionParams`, `FilmFrame`, `FilmManifest`, `AnalyzeOptions`, `ExportOptions`, and `DetectionConfig` names are consistent across tasks.

# Film Cutter Design

## Context

The tool will split scanned long-strip film into individual frame files. The sample input, `001.tiff`, is a 5995 x 22362, 16-bit RGB, uncompressed TIFF of about 769 MB. It contains two vertical film strips placed side by side on a black background. Each strip contains multiple frames, but frame boundaries are not always clean because some frames are very dark or very bright.

The first version will be an independent Python project, proposed at `/Users/itismz/Desktop/codes/film-cutter`, so it does not mix with the unrelated files currently in `/Users/itismz/Desktop/codes`.

## Goals

- Detect film strips and individual frames from large TIFF scans.
- Export each detected frame as a matched pair:
  - `0001_neg.tiff`: original negative crop.
  - `0001.tiff`: positive conversion of the same crop.
- Preserve the relationship between negative and positive files through matching numeric prefixes.
- Provide a command-line workflow for repeatable batch processing.
- Provide a simple preview workflow so detection boxes can be inspected before export.
- Keep the design practical for very large images.

## Non-Goals

- Professional-grade color correction in the first version.
- Full manual image editor behavior.
- Support for every possible film layout in the first version.
- Silent exporting when detection confidence is poor.

## Recommended Approach

Build a CLI-first Python tool with a simple local preview UI.

The CLI core will handle analysis, metadata, cropping, and export. The preview UI will read the same metadata and show detected crop boxes on a scaled preview. This keeps the batch workflow scriptable while still making it possible to catch or correct bad detections before writing final files.

## Commands

### Analyze

```bash
filmcut analyze 001.tiff --out runs/001
```

Responsibilities:

- Read image metadata.
- Create a downsampled preview suitable for detection and display.
- Detect film strip regions against the dark background.
- Detect frame boxes inside each strip.
- Write `runs/001/frames.json`.
- Write an overlay preview image showing detected strip and frame boxes.
- Write warnings for uncertain detections.

### Preview

```bash
filmcut preview runs/001/frames.json
```

Responsibilities:

- Serve or open a local preview page.
- Display the downsampled image with frame overlays.
- Show frame order, confidence, and warnings.
- First version requirement: inspect detection results.
- Later enhancement: drag/edit boxes and save updated `frames.json`.

### Export

```bash
filmcut export 001.tiff --frames runs/001/frames.json --out output
```

Responsibilities:

- Read crop boxes from `frames.json`.
- Crop from the original high-resolution TIFF.
- Export one negative TIFF and one positive TIFF per frame.
- Preserve 16-bit TIFF output where supported by the image stack.
- Skip or warn on invalid frame definitions instead of producing misleading output.

## Detection Design

The first detector will target the sample layout:

1. Work on a downsampled copy for detection to keep memory and runtime reasonable.
2. Find long vertical film strip regions by separating non-background content from the black background.
3. Sort strip regions left to right.
4. For each strip, compute vertical projection signals from edge strength, brightness changes, and border-like separators.
5. Propose frame boundaries from stable separator candidates and expected minimum frame heights.
6. Expand each frame box by configurable margins.
7. Assign a confidence score based on boundary clarity, frame height consistency, and strip containment.

Important parameters:

- `--min-frame-height`
- `--margin`
- `--strip-threshold`
- `--separator-threshold`
- `--expected-strips`, default `2`
- `--start-index`, default `1`

The detector should emit warnings when:

- The number of detected strips differs from the expected count.
- A frame has an abnormal height.
- A boundary has low confidence.
- A crop would extend outside the image.

## Output Rules

Default frame order:

1. Sort film strips from left to right.
2. Within each strip, sort frames from top to bottom.
3. Number continuously across all frames.

Example:

```text
output/
  0001_neg.tiff
  0001.tiff
  0002_neg.tiff
  0002.tiff
```

This ordering is stable for the provided two-strip vertical scan. Interleaving frames by vertical position is outside the first version.

## Positive Conversion

The positive output will apply a basic negative-to-positive conversion:

1. Invert the crop.
2. Estimate black and white points from robust percentiles.
3. Stretch tonal range.
4. Apply optional light color balancing.

The first version aims to produce readable preview-quality positives for review and selection. It will not attempt full film stock profiling or advanced color grading.

## Metadata

`frames.json` will store:

- Source image path.
- Source dimensions and bit depth.
- Preview image path.
- Detection parameters.
- Warnings.
- For each frame:
  - Frame index.
  - Strip index.
  - Crop box in original pixel coordinates.
  - Crop box in preview coordinates.
  - Confidence score.
  - Negative output filename.
  - Positive output filename.

This allows export to be rerun without re-analysis and makes manual correction possible.

## Error Handling

The tool must avoid silent bad output.

- If no strips are detected, `analyze` fails and writes the reason.
- If some frames are uncertain, `analyze` succeeds but records warnings.
- If `export` receives missing or invalid crop boxes, it skips those frames and reports them.
- If the image library cannot preserve 16-bit TIFF for an output, the tool reports the conversion rather than hiding it.

## Testing

Automated tests will focus on small synthetic images:

- Strip detection on dark background.
- Frame boundary detection with bright, dark, and mixed frames.
- Naming and numbering.
- `frames.json` round trip.
- Negative crop export.
- Basic positive conversion.

Manual verification will use `001.tiff`:

- Confirm two strips are detected.
- Confirm frame boxes align with visible frame boundaries in the overlay.
- Confirm paired filenames are produced.
- Confirm positives are viewable and associated with their matching negative crops.

## Implementation Notes

Candidate stack:

- Python 3.
- `numpy` for projection and image math.
- `Pillow` or `tifffile` for TIFF handling.
- `opencv-python` only if edge detection and contour handling need it.
- A small local web preview can be implemented with a static HTML file or lightweight Python server.

The implementation should minimize full-resolution processing during analysis. Full-resolution reads should happen mainly during export, where each crop is processed one frame at a time.

## Approved Scope

The approved first version is:

- New standalone Python project.
- CLI commands: `analyze`, `preview`, `export`.
- Sample-aware detection for two vertical strips.
- Paired negative and positive TIFF export.
- Stable naming like `0001_neg.tiff` and `0001.tiff`.
- Preview overlay before export.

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

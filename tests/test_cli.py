from pathlib import Path
import subprocess
import sys

import pytest

from filmcut.analyze import AnalyzeError, AnalyzeOptions
from filmcut.cli import build_parser, main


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


def test_module_help_prints_usage_with_subcommands():
    result = subprocess.run(
        [sys.executable, "-m", "filmcut.cli", "--help"],
        check=True,
        capture_output=True,
        text=True,
    )

    assert "usage:" in result.stdout
    assert "analyze" in result.stdout
    assert "preview" in result.stdout
    assert "export" in result.stdout


def test_main_runs_analyze_command(monkeypatch, capsys, tmp_path):
    manifest_path = tmp_path / "runs" / "001" / "frames.json"
    captured = {}

    def fake_analyze_source(options):
        captured["options"] = options
        return manifest_path

    monkeypatch.setattr("filmcut.analyze.analyze_source", fake_analyze_source)

    exit_code = main(
        [
            "analyze",
            "001.tiff",
            "--out",
            "runs/001",
            "--expected-strips",
            "3",
            "--start-index",
            "9",
            "--min-frame-height",
            "35",
            "--margin",
            "2",
            "--strip-threshold",
            "0.2",
            "--separator-threshold",
            "0.3",
            "--preview-max-size",
            "240",
        ]
    )

    options = captured["options"]
    assert exit_code == 0
    assert isinstance(options, AnalyzeOptions)
    assert options.source == Path("001.tiff")
    assert options.out_dir == Path("runs/001")
    assert options.expected_strips == 3
    assert options.start_index == 9
    assert options.min_frame_height == 35
    assert options.margin == 2
    assert options.strip_threshold == 0.2
    assert options.separator_threshold == 0.3
    assert options.preview_max_size == 240
    assert capsys.readouterr().out == f"Wrote {manifest_path}\n"


def test_main_reports_analyze_error_without_traceback(monkeypatch, capsys):
    def fake_analyze_source(options):
        raise AnalyzeError("No usable frames detected")

    monkeypatch.setattr("filmcut.analyze.analyze_source", fake_analyze_source)

    exit_code = main(["analyze", "blank.tiff", "--out", "runs/blank"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "No usable frames detected" in captured.err
    assert "Traceback" not in captured.err
    assert captured.out == ""


def test_main_reports_missing_analyze_source_without_traceback(tmp_path: Path, capsys):
    exit_code = main(["analyze", str(tmp_path / "missing.tiff"), "--out", str(tmp_path / "run")])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Cannot read source TIFF" in captured.err
    assert "Traceback" not in captured.err
    assert captured.out == ""


def test_main_runs_export_command(monkeypatch, capsys):
    captured = {}
    written = [Path("output/0001_neg.tiff"), Path("output/0001.tiff")]

    def fake_export_frames(options):
        captured["options"] = options
        return written

    monkeypatch.setattr("filmcut.export.export_frames", fake_export_frames)

    exit_code = main(["export", "001.tiff", "--frames", "runs/001/frames.json", "--out", "output"])

    from filmcut.export import ExportOptions

    options = captured["options"]
    assert exit_code == 0
    assert isinstance(options, ExportOptions)
    assert options.source == Path("001.tiff")
    assert options.frames == Path("runs/001/frames.json")
    assert options.out_dir == Path("output")
    assert capsys.readouterr().out == "Wrote 2 files to output\n"


def test_main_reports_export_error_without_traceback(monkeypatch, capsys):
    from filmcut.export import ExportError

    def fake_export_frames(options):
        raise ExportError("Invalid manifest")

    monkeypatch.setattr("filmcut.export.export_frames", fake_export_frames)

    exit_code = main(["export", "001.tiff", "--frames", "runs/001/frames.json", "--out", "output"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Invalid manifest" in captured.err
    assert "Traceback" not in captured.err
    assert captured.out == ""


def test_main_reports_invalid_export_manifest_without_traceback(tmp_path: Path, capsys):
    source = tmp_path / "source.tiff"
    frames = tmp_path / "frames.json"
    source.write_bytes(b"not a real tiff")
    frames.write_text("{not-json", encoding="utf-8")

    exit_code = main(["export", str(source), "--frames", str(frames), "--out", str(tmp_path / "output")])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Invalid frame manifest" in captured.err
    assert "Traceback" not in captured.err
    assert captured.out == ""


def test_main_runs_preview_command(monkeypatch, capsys):
    captured = {}
    html_path = Path("runs/001/preview.html")

    def fake_write_preview_html(frames):
        captured["frames"] = frames
        return html_path

    monkeypatch.setattr("filmcut.preview.write_preview_html", fake_write_preview_html)

    exit_code = main(["preview", "runs/001/frames.json", "--no-open"])

    assert exit_code == 0
    assert captured["frames"] == Path("runs/001/frames.json")
    assert capsys.readouterr().out == f"Wrote {html_path}\n"


def test_main_reports_invalid_preview_manifest_without_traceback(tmp_path: Path, capsys):
    frames = tmp_path / "frames.json"
    frames.write_text("{not-json", encoding="utf-8")

    exit_code = main(["preview", str(frames), "--no-open"])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Invalid frame manifest" in captured.err
    assert "Traceback" not in captured.err
    assert captured.out == ""

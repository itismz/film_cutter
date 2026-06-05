import pytest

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


@pytest.mark.parametrize(
    "argv",
    [
        ["analyze", "001.tiff", "--out", "runs/001"],
        ["preview", "runs/001/frames.json", "--no-open"],
        ["export", "001.tiff", "--frames", "runs/001/frames.json", "--out", "output"],
    ],
)
def test_main_rejects_unimplemented_commands(argv, capsys):
    with pytest.raises(SystemExit) as exc_info:
        main(argv)

    assert exc_info.value.code == 2
    assert "not implemented" in capsys.readouterr().err

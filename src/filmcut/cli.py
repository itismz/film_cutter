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

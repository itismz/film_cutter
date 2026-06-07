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
    if args.command == "analyze":
        from pathlib import Path
        import sys

        from filmcut.analyze import AnalyzeError, AnalyzeOptions, analyze_source

        try:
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
        except AnalyzeError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        print(f"Wrote {manifest_path}")
        return 0
    if args.command == "export":
        from pathlib import Path
        import sys

        from filmcut.export import ExportError, ExportOptions, export_frames

        try:
            written = export_frames(
                ExportOptions(source=Path(args.source), frames=Path(args.frames), out_dir=Path(args.out))
            )
        except ExportError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        print(f"Wrote {len(written)} files to {args.out}")
        return 0
    if args.command == "preview":
        from pathlib import Path
        import sys

        from filmcut.preview import PreviewError, write_preview_html

        try:
            html_path = write_preview_html(Path(args.frames))
        except PreviewError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        print(f"Wrote {html_path}")
        if not args.no_open:
            print("Open the preview file in a browser to inspect detected frames.")
        return 0
    parser.error(f"Command is not implemented yet: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

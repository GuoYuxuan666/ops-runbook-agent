"""Command-line interface for Ops Runbook Agent."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import analyze, load_runbooks
from .grok_client import GrokNotConfigured, analyze_with_grok


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ops-runbook-agent",
        description=(
            "Turn a synthetic or sanitized operations log into a structured, "
            "read-only incident triage report."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_parser = subparsers.add_parser("analyze", help="Analyze a log file")
    analyze_parser.add_argument("log_file", help="Path to a .log or .txt file, or - for stdin")
    analyze_parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    analyze_parser.add_argument("--output", help="Write the report to this file instead of stdout")
    analyze_parser.add_argument(
        "--ai",
        choices=["none", "grok"],
        default="none",
        help="Optional advisory AI analysis over redacted evidence (default: none)",
    )
    analyze_parser.add_argument("--runbooks", help="Path to a custom runbooks.json")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.log_file == "-":
        log_text = sys.stdin.read()
    else:
        log_path = Path(args.log_file)
        if not log_path.is_file():
            print(f"error: log file not found: {log_path}", file=sys.stderr)
            return 2
        log_text = log_path.read_text(encoding="utf-8", errors="replace")

    runbooks = load_runbooks(args.runbooks) if args.runbooks else None
    report = analyze(log_text, runbooks=runbooks)

    if args.ai == "grok":
        try:
            report.ai_analysis = analyze_with_grok(report)
        except GrokNotConfigured as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        except RuntimeError as exc:
            # The deterministic report is still useful; say what failed.
            report.notes.append(f"Grok analysis unavailable: {exc}")

    output = (
        json.dumps(report.to_dict(), ensure_ascii=False, indent=2)
        if args.format == "json"
        else report.to_markdown()
    )
    if args.output:
        Path(args.output).write_text(output + "\n", encoding="utf-8")
        print(f"Wrote {args.output}")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

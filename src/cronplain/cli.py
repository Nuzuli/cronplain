"""Command-line interface for cronplain."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime

from cronplain import __version__
from cronplain.core import CronError, explain, next_runs

_DOWS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_DOWS_ID = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def _parse_from(text: str) -> datetime:
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        raise CronError(
            f"cannot parse --from value {text!r} (use e.g. 2026-12-09 08:00)"
        ) from None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cronplain",
        description="Translate a cron expression into plain human language.",
    )
    parser.add_argument(
        "expression",
        nargs="+",
        help="cron expression, e.g. \"*/15 9-17 * * 1-5\" or @daily",
    )
    parser.add_argument(
        "--lang",
        choices=["en", "id"],
        default="en",
        help="explanation language: English (en) or Indonesian (id)",
    )
    parser.add_argument(
        "--next",
        type=int,
        default=0,
        metavar="N",
        help="also show the next N run times",
    )
    parser.add_argument(
        "--from",
        dest="from_text",
        default=None,
        metavar="WHEN",
        help="calculate next runs from this moment (default: now)",
    )
    parser.add_argument("--version", action="version", version=f"cronplain {__version__}")
    args = parser.parse_args(argv)

    expression = " ".join(args.expression)
    try:
        print(explain(expression, lang=args.lang))
        if args.next > 0:
            start = _parse_from(args.from_text) if args.from_text else datetime.now()
            runs = next_runs(expression, args.next, start)
            dows = _DOWS_ID if args.lang == "id" else _DOWS_EN
            print()
            print("Jadwal berikutnya:" if args.lang == "id" else "Next runs:")
            for run in runs:
                stamp = run.strftime("%Y-%m-%d %H:%M")
                print(f"  {stamp} ({dows[run.weekday()]})")
            if not runs:
                print("  (none found)" if args.lang == "en" else "  (tidak ditemukan)")
    except CronError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

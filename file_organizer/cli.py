"""Command-line interface for Smart File Organizer."""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .organizer import (
    build_plan,
    execute_plan,
    find_duplicates,
    load_categories,
)
from .reporting import write_report

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config" / "categories.json"


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="file-organizer",
        description="Safely organize files by type and detect duplicates.",
    )
    parser.add_argument("--source", required=True, type=Path, help="Folder to scan.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Category JSON config.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Preview only (default).")
    mode.add_argument("--apply", action="store_true", help="Move files.")
    parser.add_argument("--duplicates", action="store_true", help="Find duplicate files.")
    parser.add_argument("--report", type=Path, help="Write action results to CSV.")
    parser.add_argument("--exclude", action="append", default=[], help="Directory name to skip; repeatable.")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = create_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    try:
        categories = load_categories(args.config)
        source = args.source.expanduser().resolve()
        print(f"Scanning: {source}")

        if args.duplicates:
            duplicate_groups = find_duplicates(source, args.exclude)
            if not duplicate_groups:
                print("No duplicate files found.")
            else:
                print(f"Found {len(duplicate_groups)} duplicate group(s):")
                for digest, paths in duplicate_groups.items():
                    print(f"\nSHA-256: {digest}")
                    for path in paths:
                        print(f"  {path}")
            return 0

        plan = build_plan(source, categories, args.exclude)
        apply_changes = bool(args.apply)
        print(f"Mode: {'APPLY' if apply_changes else 'DRY RUN'}")
        results = execute_plan(plan, apply=apply_changes)

        if not results:
            print("No top-level files need organizing.")
        for result in results:
            relative_source = result.source.relative_to(source)
            relative_destination = result.destination.relative_to(source)
            print(f"{result.status:6} {relative_source} -> {relative_destination}")

        if args.report:
            write_report(results, args.report.expanduser())
            print(f"Report written: {args.report}")

        print(f"\n{len(results)} file(s) {'moved' if apply_changes else 'previewed'}.")
        return 0
    except (ValueError, OSError) as exc:
        logging.error("%s", exc)
        return 2

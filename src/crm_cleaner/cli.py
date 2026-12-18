"""Command-line entry point: ``crm-clean``."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .pipeline import read_csv, run_files
from .push import push_contacts


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="crm-clean", description="Clean, validate and dedupe a CRM contacts CSV export.")
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("clean", help="clean a CSV and write clean.csv, rejected.csv and report.json")
    c.add_argument("input", type=Path)
    c.add_argument("-o", "--output-dir", type=Path, default=Path("out"))
    c.add_argument("--required", default="first_name,last_name", help="comma-separated required fields")
    c.add_argument("--default-country-code", default="1", help="dial code for numbers with no country (default: 1)")

    s = sub.add_parser("push", help="POST a cleaned CSV to a REST endpoint in batches")
    s.add_argument("input", type=Path)
    s.add_argument("--url", required=True)
    s.add_argument("--batch-size", type=int, default=100)
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--token-env", default="CRM_API_TOKEN", help="env var holding a bearer token")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "clean":
        required = tuple(f.strip() for f in args.required.split(",") if f.strip())
        report = run_files(args.input, args.output_dir, required, args.default_country_code)
        s = report.summary()
        print(
            f"{s['rows_in']} rows in | {s['rows_rejected']} rejected | "
            f"{s['duplicates_merged']} duplicates merged | {s['rows_out']} rows out -> {args.output_dir}"
        )
        return 0
    if args.command == "push":
        rows = read_csv(args.input)
        result = push_contacts(
            rows, args.url, token=os.environ.get(args.token_env), batch_size=args.batch_size, dry_run=args.dry_run
        )
        print(
            f"sent {result.sent} contacts in {result.batches} batches; "
            f"failed batches: {result.failed_batches or 'none'}"
        )
        return 1 if result.failed_batches else 0
    return 2


if __name__ == "__main__":
    sys.exit(main())

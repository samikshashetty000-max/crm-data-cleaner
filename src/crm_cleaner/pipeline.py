"""End-to-end cleaning pipeline: read CSV -> normalise -> validate -> dedupe -> write."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

from . import normalize as n
from .dedupe import dedupe
from .validate import DEFAULT_REQUIRED, ValidationResult, validate_row

# Map the many header spellings seen in CRM exports to one canonical name.
HEADER_ALIASES = {
    "first_name": {"first name", "firstname", "given name", "fname"},
    "last_name": {"last name", "lastname", "surname", "family name", "lname"},
    "email": {"email", "e-mail", "email address", "emailaddress1", "primary email"},
    "phone": {"phone", "phone number", "mobile", "mobilephone", "telephone1", "business phone"},
    "company": {"company", "company name", "account", "account name", "organisation", "organization"},
    "country": {"country", "country/region", "address1_country"},
    "updated_at": {"updated_at", "modified on", "modifiedon", "last modified", "updated"},
}

OUTPUT_FIELDS = ["first_name", "last_name", "email", "phone", "company", "country", "updated_at"]


def canonical_header(name: str) -> str:
    key = n.clean_text(name).lower().replace("_", " ")
    for canonical, aliases in HEADER_ALIASES.items():
        if key == canonical.replace("_", " ") or key in aliases:
            return canonical
    return n.clean_text(name).lower().replace(" ", "_")


def clean_row(raw: dict[str, str], default_country_code: str = "1") -> dict[str, str]:
    country = n.normalize_country(raw.get("country"))
    dial = n.COUNTRY_DIAL_CODES.get(country, default_country_code)
    return {
        "first_name": n.normalize_name(raw.get("first_name")),
        "last_name": n.normalize_name(raw.get("last_name")),
        "email": n.normalize_email(raw.get("email")),
        "phone": n.normalize_phone(raw.get("phone"), dial),
        "company": n.clean_text(raw.get("company")),
        "country": country,
        "updated_at": n.clean_text(raw.get("updated_at")),
    }


@dataclass
class Report:
    rows_in: int = 0
    rows_valid: int = 0
    rows_rejected: int = 0
    duplicates_merged: int = 0
    rows_out: int = 0
    issues: list[ValidationResult] = field(default_factory=list)
    duplicate_groups: list[list[int]] = field(default_factory=list)

    def summary(self) -> dict:
        return {
            "rows_in": self.rows_in,
            "rows_valid": self.rows_valid,
            "rows_rejected": self.rows_rejected,
            "duplicates_merged": self.duplicates_merged,
            "rows_out": self.rows_out,
        }


def read_csv(path: Path) -> list[dict[str, str]]:
    # utf-8-sig strips the BOM that Excel / Dynamics exports often add.
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = []
        for raw in reader:
            rows.append({canonical_header(k): (v or "") for k, v in raw.items() if k is not None})
        return rows


def write_csv(path: Path, rows: list[dict[str, str]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run(
    raw_rows: list[dict[str, str]],
    required: tuple[str, ...] = DEFAULT_REQUIRED,
    default_country_code: str = "1",
) -> tuple[list[dict[str, str]], list[dict[str, str]], Report]:
    """Run the pipeline in memory. Returns (clean_rows, rejected_rows, report)."""
    report = Report(rows_in=len(raw_rows))
    valid, rejected = [], []
    for i, raw in enumerate(raw_rows, start=2):  # row 1 is the header
        row = clean_row(raw, default_country_code)
        result = validate_row(row, raw, i, required)
        if result.errors or result.warnings:
            report.issues.append(result)
        if result.is_valid:
            valid.append(row)
        else:
            rejected.append({**raw, "row_number": str(i), "errors": "; ".join(result.errors)})
    merged, groups = dedupe(valid)
    report.rows_valid = len(valid)
    report.rows_rejected = len(rejected)
    report.duplicate_groups = groups
    report.duplicates_merged = len(valid) - len(merged)
    report.rows_out = len(merged)
    return merged, rejected, report


def run_files(
    input_path: Path,
    output_dir: Path,
    required: tuple[str, ...] = DEFAULT_REQUIRED,
    default_country_code: str = "1",
) -> Report:
    raw_rows = read_csv(input_path)
    clean, rejected, report = run(raw_rows, required, default_country_code)
    write_csv(output_dir / "clean.csv", clean, OUTPUT_FIELDS)
    raw_fields = list(raw_rows[0].keys()) if raw_rows else []
    write_csv(output_dir / "rejected.csv", rejected, raw_fields + ["row_number", "errors"])
    (output_dir / "report.json").write_text(
        json.dumps(
            {
                **report.summary(),
                "issues": [{"row": r.row_number, "errors": r.errors, "warnings": r.warnings} for r in report.issues],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return report

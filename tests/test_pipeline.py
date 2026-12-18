import csv
import json
from pathlib import Path

from crm_cleaner.cli import main
from crm_cleaner.pipeline import canonical_header, run

SAMPLE = Path(__file__).resolve().parent.parent / "sample_data" / "contacts_raw.csv"


def test_canonical_headers_cover_dynamics_and_generic_exports():
    assert canonical_header("E-mail") == "email"
    assert canonical_header("emailaddress1") == "email"
    assert canonical_header("Mobile") == "phone"
    assert canonical_header("Modified On") == "updated_at"
    assert canonical_header("Lead Source") == "lead_source"


def test_run_in_memory():
    raw = [
        {"first_name": "AVA", "last_name": "chen", "email": "Ava@Example.com", "phone": "", "country": "USA"},
        {
            "first_name": "Ava",
            "last_name": "Chen",
            "email": "ava@example.com",
            "phone": "415 555 0132",
            "country": "US",
        },
        {"first_name": "", "last_name": "X", "email": "x@example.com"},
    ]
    clean, rejected, report = run(raw)
    assert report.summary() == {
        "rows_in": 3,
        "rows_valid": 2,
        "rows_rejected": 1,
        "duplicates_merged": 1,
        "rows_out": 1,
    }
    assert clean[0]["phone"] == "+14155550132"
    assert rejected[0]["row_number"] == "4"


def test_uk_number_uses_country_dial_code():
    clean, _, _ = run([{"first_name": "A", "last_name": "B", "phone": "07700 900123", "country": "UK"}])
    assert clean[0]["phone"] == "+447700900123"


def test_cli_on_sample_data(tmp_path, capsys):
    assert main(["clean", str(SAMPLE), "-o", str(tmp_path)]) == 0
    report = json.loads((tmp_path / "report.json").read_text())
    assert report["rows_in"] == 73
    assert report["rows_rejected"] == 4
    assert report["duplicates_merged"] >= 8
    with open(tmp_path / "clean.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    emails = [r["email"] for r in rows if r["email"]]
    assert len(emails) == len(set(emails)), "clean output must not contain duplicate emails"
    assert all(r["phone"] == "" or r["phone"].startswith("+") for r in rows)
    assert "rows out" in capsys.readouterr().out

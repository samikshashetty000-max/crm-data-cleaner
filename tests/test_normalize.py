import pytest

from crm_cleaner.normalize import normalize_country, normalize_email, normalize_name, normalize_phone


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("  Jane.Doe@Example.COM ", "jane.doe@example.com"),
        ("mailto:jane@example.com", "jane@example.com"),
        ("<jane@example.com>", "jane@example.com"),
        ("jane@gmial.com", "jane@gmail.com"),
        ("o'neil+crm@example.co.uk", "o'neil+crm@example.co.uk"),
        ("bad@@example", ""),
        ("no-at-sign.example.com", ""),
        ("", ""),
        (None, ""),
    ],
)
def test_normalize_email(raw, expected):
    assert normalize_email(raw) == expected


@pytest.mark.parametrize(
    "raw, cc, expected",
    [
        ("(415) 555-0132", "1", "+14155550132"),
        ("415.555.0132", "1", "+14155550132"),
        ("1-415-555-0132", "1", "+14155550132"),
        ("+1 415 555 0132 x42", "1", "+14155550132"),
        ("415-555-0132 ext. 7", "1", "+14155550132"),
        ("07700 900123", "44", "+447700900123"),
        ("0044 7700 900123", "44", "+447700900123"),
        ("+91 98765 43210", "91", "+919876543210"),
        ("12345", "1", ""),
        ("not a phone", "1", ""),
        ("", "1", ""),
    ],
)
def test_normalize_phone(raw, cc, expected):
    assert normalize_phone(raw, cc) == expected


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("JOHN", "John"),
        ("  mary   jane ", "Mary Jane"),
        ("o'brien", "O'Brien"),
        ("MCKAY", "McKay"),
        ("ANNE-MARIE", "Anne-Marie"),
        ("VAN DER BERG", "Van der Berg"),
        ("DeShawn", "DeShawn"),  # mixed case is left alone
    ],
)
def test_normalize_name(raw, expected):
    assert normalize_name(raw) == expected


@pytest.mark.parametrize(
    "raw, expected",
    [("U.S.", "US"), ("united kingdom", "GB"), ("India", "IN"), ("fr", "FR"), ("Narnia", "Narnia"), ("", "")],
)
def test_normalize_country(raw, expected):
    assert normalize_country(raw) == expected

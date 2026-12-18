from crm_cleaner.pipeline import clean_row
from crm_cleaner.validate import validate_row


def check(raw, required=("first_name", "last_name")):
    return validate_row(clean_row(raw), raw, 2, required)


def test_valid_row():
    r = check({"first_name": "Ava", "last_name": "Chen", "email": "ava@example.com"})
    assert r.is_valid and not r.warnings


def test_missing_required_field():
    r = check({"first_name": "", "last_name": "Chen", "email": "ava@example.com"})
    assert r.errors == ["missing required field 'first_name'"]


def test_invalid_email_is_an_error_not_silently_dropped():
    r = check({"first_name": "A", "last_name": "B", "email": "bad@@example", "phone": "(415) 555-0132"})
    assert any("invalid email" in e for e in r.errors)


def test_no_contact_method():
    r = check({"first_name": "A", "last_name": "B"})
    assert r.errors == ["no contact method (email or phone)"]


def test_corrected_email_raises_warning():
    r = check({"first_name": "A", "last_name": "B", "email": "a@gmial.com"})
    assert r.is_valid
    assert r.warnings and "gmail.com" in r.warnings[0]


def test_custom_required_fields():
    r = check({"first_name": "A", "last_name": "B", "email": "a@example.com"}, required=("company",))
    assert r.errors == ["missing required field 'company'"]

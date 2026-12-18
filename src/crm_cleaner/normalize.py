"""Field-level normalisation helpers.

Each function takes a raw string from a CSV cell and returns a cleaned
string, or ``""`` when the value is empty or cannot be salvaged.
"""

from __future__ import annotations

import re
import unicodedata

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+'-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
_WS_RE = re.compile(r"\s+")

# Common typos seen in hand-typed CRM data.
_DOMAIN_FIXES = {
    "gmial.com": "gmail.com",
    "gmai.com": "gmail.com",
    "gamil.com": "gmail.com",
    "gmail.con": "gmail.com",
    "hotmial.com": "hotmail.com",
    "outlok.com": "outlook.com",
    "yaho.com": "yahoo.com",
}


def clean_text(value: str | None) -> str:
    """Trim, collapse inner whitespace and normalise Unicode (NFC)."""
    if value is None:
        return ""
    value = unicodedata.normalize("NFC", str(value))
    return _WS_RE.sub(" ", value).strip()


def normalize_name(value: str | None) -> str:
    """Title-case a person's name while keeping particles like O'Brien, McKay, van der."""
    value = clean_text(value)
    if not value:
        return ""
    if value.isupper() or value.islower():
        parts = []
        for word in value.lower().split(" "):
            if word in {"van", "von", "der", "de", "da", "di", "la", "le"}:
                parts.append(word)
                continue
            word = "-".join(p[:1].upper() + p[1:] for p in word.split("-"))
            if word.startswith("O'") and len(word) > 2:
                word = "O'" + word[2].upper() + word[3:]
            elif word.startswith("Mc") and len(word) > 2:
                word = "Mc" + word[2].upper() + word[3:]
            parts.append(word)
        if parts:
            parts[0] = parts[0][:1].upper() + parts[0][1:]
        return " ".join(parts)
    return value  # mixed case: assume the user typed it deliberately


def normalize_email(value: str | None) -> str:
    """Lower-case, trim, fix common domain typos. Returns "" if invalid."""
    value = clean_text(value).lower()
    value = value.removeprefix("mailto:")
    value = value.strip("<>").replace(" ", "")
    if not value or "@" not in value:
        return ""
    local, _, domain = value.rpartition("@")
    domain = _DOMAIN_FIXES.get(domain, domain)
    value = f"{local}@{domain}"
    return value if _EMAIL_RE.match(value) else ""


def normalize_phone(value: str | None, default_country_code: str = "1") -> str:
    """Return a phone number in E.164 form (``+<country><number>``), or "".

    This is deliberately simple and dependency-free. It handles:
      * spaces, dots, dashes, brackets
      * ``00`` international prefix -> ``+``
      * extensions (``x123``, ``ext. 123``) which are dropped
      * national numbers with a leading trunk ``0`` (UK/IN/AU style)
      * 10-digit numbers without a country code -> default_country_code

    For production use across many countries, swap in the ``phonenumbers``
    library; the function signature is designed so that is a drop-in change.
    """
    value = clean_text(value)
    if not value:
        return ""
    value = re.split(r"(?i)\s*(?:ext\.?|x|#)\s*\d+$", value)[0]
    has_plus = value.startswith("+")
    digits = re.sub(r"\D", "", value)
    if not digits:
        return ""
    if not has_plus and digits.startswith("00"):
        digits, has_plus = digits[2:], True
    if not has_plus:
        if digits.startswith("0"):
            digits = default_country_code + digits.lstrip("0")
        elif len(digits) == 10:
            digits = default_country_code + digits
        elif len(digits) == 11 and digits.startswith(default_country_code):
            pass
        else:
            return ""
    # E.164 allows at most 15 digits; anything under 8 is not a real number.
    if not 8 <= len(digits) <= 15:
        return ""
    return "+" + digits


def normalize_country(value: str | None) -> str:
    """Map common country spellings to ISO 3166-1 alpha-2 codes."""
    value = clean_text(value)
    if not value:
        return ""
    key = value.lower().replace(".", "")
    aliases = {
        "us": "US",
        "usa": "US",
        "united states": "US",
        "united states of america": "US",
        "america": "US",
        "uk": "GB",
        "gb": "GB",
        "united kingdom": "GB",
        "great britain": "GB",
        "england": "GB",
        "in": "IN",
        "ind": "IN",
        "india": "IN",
        "ca": "CA",
        "canada": "CA",
        "au": "AU",
        "australia": "AU",
        "de": "DE",
        "germany": "DE",
        "deutschland": "DE",
        "ae": "AE",
        "uae": "AE",
        "united arab emirates": "AE",
        "sg": "SG",
        "singapore": "SG",
    }
    return aliases.get(key, value.upper() if len(value) == 2 else value)


COUNTRY_DIAL_CODES = {"US": "1", "CA": "1", "GB": "44", "IN": "91", "AU": "61", "DE": "49", "AE": "971", "SG": "65"}

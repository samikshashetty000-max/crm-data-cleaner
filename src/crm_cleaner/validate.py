"""Row-level validation rules."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ValidationResult:
    row_number: int
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors


DEFAULT_REQUIRED = ("first_name", "last_name")


def validate_row(
    row: dict[str, str],
    raw: dict[str, str],
    row_number: int,
    required: tuple[str, ...] = DEFAULT_REQUIRED,
) -> ValidationResult:
    """Validate a *cleaned* row, using the *raw* row to explain what went wrong.

    Rules:
      * every ``required`` field must be non-empty
      * a contact needs at least one way to reach them (email or phone)
      * an email/phone that was present in the raw data but failed to
        normalise is reported as an error, so data is never silently lost
    """
    result = ValidationResult(row_number)

    for name in required:
        if not row.get(name):
            result.errors.append(f"missing required field '{name}'")

    for name in ("email", "phone"):
        if raw.get(name, "").strip() and not row.get(name):
            result.errors.append(f"invalid {name}: {raw[name].strip()!r}")

    if not row.get("email") and not row.get("phone") and not any("invalid" in e for e in result.errors):
        result.errors.append("no contact method (email or phone)")

    if row.get("email") and raw.get("email", "").strip().lower() != row["email"]:
        result.warnings.append(f"email changed: {raw['email'].strip()!r} -> {row['email']!r}")

    return result

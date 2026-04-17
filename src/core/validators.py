"""Input validators for PAMS.

Each validator raises ValidationError on failure and returns None on success.
Author: Aceline - 24019399
"""
from __future__ import annotations

import re
from datetime import date, datetime

from src.core.exceptions import ValidationError


# UK National Insurance number: 2 letters + 6 digits + 1 letter (A-D)
NI_REGEX = re.compile(r"^[A-CEGHJ-PR-TW-Z][A-CEGHJ-NPR-TW-Z]\d{6}[A-D]$")

# Basic email: local@domain.tld
EMAIL_REGEX = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")

# UK phone: optional +44 or 0 prefix, then 9-10 digits. Allows spaces.
PHONE_REGEX = re.compile(r"^(\+44\s?|0)\d{3,4}\s?\d{3}\s?\d{3,4}$")


def validate_required(value, field_name: str) -> None:
    """Raise if value is None or empty string."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError(f"{field_name} is required")


def validate_ni_number(ni: str) -> None:
    """Validate UK National Insurance number format."""
    validate_required(ni, "National Insurance number")
    if not NI_REGEX.match(ni.upper().replace(" ", "")):
        raise ValidationError(
            f"Invalid NI number: '{ni}'. Expected format: 'AB123456C'"
        )


def validate_email(email: str) -> None:
    """Validate email format."""
    validate_required(email, "Email")
    if not EMAIL_REGEX.match(email):
        raise ValidationError(f"Invalid email: '{email}'")


def validate_phone(phone: str) -> None:
    """Validate UK phone number format."""
    validate_required(phone, "Phone")
    if not PHONE_REGEX.match(phone.strip()):
        raise ValidationError(
            f"Invalid phone: '{phone}'. Expected UK format, e.g. '07123 456789' or '+447123456789'"
        )


def validate_date(value, field_name: str = "Date") -> date:
    """Validate a date or date string. Returns a date object."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str):
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            raise ValidationError(
                f"Invalid {field_name}: '{value}'. Expected format: YYYY-MM-DD"
            )
    raise ValidationError(f"{field_name} must be a date or YYYY-MM-DD string")


def validate_date_of_birth(dob) -> date:
    """DOB must be a valid past date and the person must be >= 18."""
    dob_date = validate_date(dob, "Date of birth")
    today = date.today()
    if dob_date >= today:
        raise ValidationError("Date of birth must be in the past")
    age = today.year - dob_date.year - (
        (today.month, today.day) < (dob_date.month, dob_date.day)
    )
    if age < 18:
        raise ValidationError("Tenant must be at least 18 years old")
    return dob_date
"""Complaint submission form dialog.
Author: Aceline - 24019399
"""
from __future__ import annotations

from datetime import date, datetime


_STATUS_LABELS: dict[str, str] = {
    "ACTIVE": "Active",
    "INACTIVE": "Inactive",
    "BLACKLISTED": "Blacklisted",
}


def format_tenant_name(first_name: str, last_name: str) -> str:
    return f"{first_name} {last_name}".strip()


def format_tenant_status(value: str | None) -> str:
    normalized = (value or "").strip().upper()
    return _STATUS_LABELS.get(normalized, value or "—")


def format_optional(value: str | None) -> str:
    cleaned = (value or "").strip()
    return cleaned or "—"


def format_date(value: date | datetime | None) -> str:
    if value is None:
        return "—"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    return value.isoformat()

"""Presenter that transforms payment / invoice domain objects into
display-friendly formats consumed by PySide6 views.

Author: Onel - 23036364
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from src.repositories.invoice_repository import InvoiceRecord
from src.repositories.payment_repository import PaymentRecord
from src.services.billing_service import ReceiptData


# ── Display row dataclasses ─────────────────────────────────────────────

@dataclass
class PaymentDisplayRow:
    id: int
    invoice_number: str
    tenant_name: str
    payment_date: str
    amount: str
    method: str
    status: str
    reference: str


@dataclass
class InvoiceDisplayRow:
    id: int
    invoice_number: str
    tenant_name: str
    apartment: str
    issue_date: str
    due_date: str
    amount: str
    status: str


@dataclass
class ReceiptDisplay:
    receipt_number: str
    invoice_number: str
    tenant_name: str
    apartment: str
    payment_date: str
    amount: str
    method: str
    reference: str


# ── Formatting constants ────────────────────────────────────────────────

_METHOD_LABELS: dict[str, str] = {
    "CASH": "Cash",
    "BANK_TRANSFER": "Bank Transfer",
    "CARD": "Card",
    "OTHER": "Other",
}

_PAYMENT_STATUS_LABELS: dict[str, str] = {
    "PENDING": "Pending",
    "SUCCESS": "Success",
    "FAILED": "Failed",
    "REFUNDED": "Refunded",
}

_INVOICE_STATUS_LABELS: dict[str, str] = {
    "DRAFT": "Draft",
    "ISSUED": "Issued",
    "PARTIALLY_PAID": "Partially Paid",
    "PAID": "Paid",
    "OVERDUE": "Overdue",
    "CANCELLED": "Cancelled",
}


# ── Presenter functions ─────────────────────────────────────────────────

def format_payment_row(rec: PaymentRecord) -> PaymentDisplayRow:
    return PaymentDisplayRow(
        id=rec.id,
        invoice_number=rec.invoice_number or "—",
        tenant_name=rec.tenant_name or "—",
        payment_date=_fmt_date(rec.payment_date),
        amount=_fmt_money(rec.amount),
        method=_METHOD_LABELS.get(rec.payment_method, rec.payment_method),
        status=_PAYMENT_STATUS_LABELS.get(rec.payment_status, rec.payment_status),
        reference=rec.reference_no or "—",
    )


def format_invoice_row(rec: InvoiceRecord) -> InvoiceDisplayRow:
    tenant_name = " ".join(
        filter(None, [rec.tenant_first_name, rec.tenant_last_name])
    ) or "—"
    return InvoiceDisplayRow(
        id=rec.id,
        invoice_number=rec.invoice_number,
        tenant_name=tenant_name,
        apartment=rec.apartment_number or "—",
        issue_date=_fmt_date(rec.issue_date),
        due_date=_fmt_date(rec.due_date),
        amount=_fmt_money(rec.amount),
        status=_INVOICE_STATUS_LABELS.get(rec.invoice_status, rec.invoice_status),
    )


def format_receipt(data: ReceiptData) -> ReceiptDisplay:
    return ReceiptDisplay(
        receipt_number=data.receipt_number,
        invoice_number=data.invoice_number,
        tenant_name=data.tenant_name,
        apartment=data.apartment_number,
        payment_date=_fmt_date(data.payment_date),
        amount=_fmt_money(data.amount),
        method=_METHOD_LABELS.get(data.payment_method, data.payment_method),
        reference=data.reference_no or "—",
    )


# ── Helpers ─────────────────────────────────────────────────────────────

def _fmt_date(d: date | None) -> str:
    if d is None:
        return "—"
    return d.strftime("%d %b %Y")


def _fmt_money(amount: Decimal | float | int) -> str:
    return f"£{Decimal(str(amount)):,.2f}"
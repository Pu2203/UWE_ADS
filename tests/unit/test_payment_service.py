"""Unit tests for PaymentService.
Author: Onel - 23036364
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

import src.services.payment_service as payment_service_module
from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.services.payment_service import PaymentService, RecordPaymentData


# ── Fake helpers ────────────────────────────────────────────────────────


class _FakeSession:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeInvoiceRepo:
    def __init__(self, invoice=None, total_paid=Decimal("0")):
        self._invoice = invoice
        self._total_paid = total_paid
        self.updated_status: list[tuple[int, str]] = []

    def get_by_id(self, invoice_id):
        return self._invoice

    def get_total_paid(self, invoice_id):
        return self._total_paid

    def update_status(self, invoice_id, new_status):
        self.updated_status.append((invoice_id, new_status))

    def list_all(self, **kwargs):
        if self._invoice:
            return [self._invoice]
        return []


class _FakePaymentRepo:
    def __init__(self, payment=None):
        self._payment = payment
        self.created_payload: dict | None = None
        self.updated_status: list[tuple[int, str]] = []
        self.resolved_invoice_ids: list[int] = []

    def get_by_id(self, payment_id):
        return self._payment

    def list_all(self, **kwargs):
        if self._payment:
            return [self._payment]
        return []

    def create(self, **kwargs):
        self.created_payload = kwargs
        return 42

    def update_status(self, payment_id, new_status):
        self.updated_status.append((payment_id, new_status))

    def resolve_late_payment_events(self, invoice_id):
        self.resolved_invoice_ids.append(invoice_id)


def _sample_invoice(status="ISSUED", amount=Decimal("1200.00")):
    return SimpleNamespace(
        id=10,
        lease_id=1,
        invoice_number="INV-000001",
        issue_date=date(2025, 6, 1),
        due_date=date(2025, 7, 1),
        amount=amount,
        invoice_status=status,
        tenant_first_name="Alice",
        tenant_last_name="Smith",
        apartment_number="A-101",
    )


def _sample_payment(status="SUCCESS"):
    return SimpleNamespace(
        id=42,
        invoice_id=10,
        recorded_by_employee_id=1,
        payment_date=date(2025, 6, 15),
        amount=Decimal("1200.00"),
        payment_method="BANK_TRANSFER",
        payment_status=status,
        reference_no="TXN-001",
        invoice_number="INV-000001",
        tenant_name="Alice Smith",
    )


# ── Tests ───────────────────────────────────────────────────────────────


def test_record_payment_validates_amount():
    service = PaymentService()
    data = RecordPaymentData(
        invoice_id=1, amount=Decimal("0"), payment_method="CASH"
    )
    with pytest.raises(ValidationError, match="greater than zero"):
        service.record_payment(data)


def test_record_payment_validates_method():
    service = PaymentService()
    data = RecordPaymentData(
        invoice_id=1, amount=Decimal("100"), payment_method="BITCOIN"
    )
    with pytest.raises(ValidationError, match="Invalid payment method"):
        service.record_payment(data)


def test_record_payment_raises_when_invoice_not_found(monkeypatch):
    service = PaymentService()
    fake_inv = _FakeInvoiceRepo(invoice=None)
    fake_pay = _FakePaymentRepo()

    monkeypatch.setattr(payment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(payment_service_module, "InvoiceRepository", lambda _s: fake_inv)
    monkeypatch.setattr(payment_service_module, "PaymentRepository", lambda _s: fake_pay)

    data = RecordPaymentData(
        invoice_id=999, amount=Decimal("100"), payment_method="CASH"
    )
    with pytest.raises(NotFoundError):
        service.record_payment(data)


def test_record_payment_blocks_paid_invoice(monkeypatch):
    service = PaymentService()
    fake_inv = _FakeInvoiceRepo(invoice=_sample_invoice(status="PAID"))
    fake_pay = _FakePaymentRepo()

    monkeypatch.setattr(payment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(payment_service_module, "InvoiceRepository", lambda _s: fake_inv)
    monkeypatch.setattr(payment_service_module, "PaymentRepository", lambda _s: fake_pay)

    data = RecordPaymentData(
        invoice_id=10, amount=Decimal("100"), payment_method="CASH"
    )
    with pytest.raises(OperationNotAllowedError):
        service.record_payment(data)


def test_record_payment_full_amount_marks_paid(monkeypatch):
    service = PaymentService()
    invoice = _sample_invoice(amount=Decimal("1200.00"))
    fake_inv = _FakeInvoiceRepo(invoice=invoice, total_paid=Decimal("1200.00"))
    fake_pay = _FakePaymentRepo()

    monkeypatch.setattr(payment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(payment_service_module, "InvoiceRepository", lambda _s: fake_inv)
    monkeypatch.setattr(payment_service_module, "PaymentRepository", lambda _s: fake_pay)

    data = RecordPaymentData(
        invoice_id=10, amount=Decimal("1200.00"), payment_method="BANK_TRANSFER"
    )
    pid = service.record_payment(data)

    assert pid == 42
    assert fake_pay.created_payload is not None
    assert ("10", "PAID") == (
        str(fake_inv.updated_status[0][0]),
        fake_inv.updated_status[0][1],
    )
    assert 10 in fake_pay.resolved_invoice_ids


def test_record_payment_partial_marks_partially_paid(monkeypatch):
    service = PaymentService()
    invoice = _sample_invoice(amount=Decimal("1200.00"))
    fake_inv = _FakeInvoiceRepo(invoice=invoice, total_paid=Decimal("500.00"))
    fake_pay = _FakePaymentRepo()

    monkeypatch.setattr(payment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(payment_service_module, "InvoiceRepository", lambda _s: fake_inv)
    monkeypatch.setattr(payment_service_module, "PaymentRepository", lambda _s: fake_pay)

    data = RecordPaymentData(
        invoice_id=10, amount=Decimal("500.00"), payment_method="CARD"
    )
    service.record_payment(data)

    assert fake_inv.updated_status[-1] == (10, "PARTIALLY_PAID")


def test_refund_payment_raises_for_non_success(monkeypatch):
    service = PaymentService()
    fake_pay = _FakePaymentRepo(payment=_sample_payment(status="FAILED"))
    fake_inv = _FakeInvoiceRepo()

    monkeypatch.setattr(payment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(payment_service_module, "InvoiceRepository", lambda _s: fake_inv)
    monkeypatch.setattr(payment_service_module, "PaymentRepository", lambda _s: fake_pay)

    with pytest.raises(OperationNotAllowedError, match="Only successful"):
        service.refund_payment(42)


def test_list_payments_returns_records(monkeypatch):
    service = PaymentService()
    fake_pay = _FakePaymentRepo(payment=_sample_payment())

    monkeypatch.setattr(payment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(payment_service_module, "PaymentRepository", lambda _s: fake_pay)

    result = service.list_payments()
    assert len(result) == 1
    assert result[0].id == 42


def test_get_payment_raises_when_missing(monkeypatch):
    service = PaymentService()
    fake_pay = _FakePaymentRepo(payment=None)

    monkeypatch.setattr(payment_service_module, "get_session", lambda: _FakeSession())
    monkeypatch.setattr(payment_service_module, "PaymentRepository", lambda _s: fake_pay)

    with pytest.raises(NotFoundError):
        service.get_payment(999)
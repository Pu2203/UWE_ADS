"""Controller for complaint management screen.
Author: Aceline - 24019399
"""
from __future__ import annotations

from PySide6.QtWidgets import QDialog, QMessageBox

from src.core.exceptions import NotFoundError, ValidationError
from src.core.session_state import SessionUser
from src.services.complaint_service import ComplaintService
from src.views.complaint.complaint_form_view import ComplaintFormView
from src.views.complaint.complaint_list_view import ComplaintListView


class ComplaintController:
    def __init__(self, user: SessionUser) -> None:
        self._user = user
        self._service = ComplaintService()
        self._view = ComplaintListView()
        self._connect_signals()
        self._refresh()

    def get_view(self) -> ComplaintListView:
        return self._view

    # ── Signal connections ──────────────────────────────

    def _connect_signals(self) -> None:
        self._view.add_requested.connect(self._on_add)
        self._view.status_change_requested.connect(self._on_status_change)
        self._view.filter_changed.connect(self._on_filter)

    # ── Refresh ─────────────────────────────────────────

    def _refresh(self) -> None:
        rows = self._service.list_complaints()
        self._view.load_data(rows)

    # ── Handlers ────────────────────────────────────────

    def _on_add(self) -> None:
        dialog = ComplaintFormView(parent=self._view)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            try:
                self._service.submit_complaint(
                    tenant_id=data["tenant_id"],
                    description=data["description"],
                    apartment_id=data["apartment_id"],
                )
                self._refresh()
                QMessageBox.information(
                    self._view, "Success", "Complaint submitted successfully."
                )
            except (ValidationError, NotFoundError) as exc:
                QMessageBox.warning(self._view, "Error", str(exc))
            except Exception as exc:
                QMessageBox.critical(self._view, "Error", str(exc))

    def _on_status_change(self, complaint_id: int, new_status: str) -> None:
        try:
            self._service.update_status(
                complaint_id,
                new_status,
                handled_by_employee_id=self._user.id,
            )
            self._refresh()
        except ValidationError as exc:
            QMessageBox.warning(self._view, "Validation Error", str(exc))
        except NotFoundError as exc:
            QMessageBox.warning(self._view, "Not Found", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_filter(self, status: str) -> None:
        if status and status != "ALL":
            try:
                rows = self._service.list_by_status(status)
            except ValidationError:
                rows = self._service.list_complaints()
        else:
            rows = self._service.list_complaints()
        self._view.load_data(rows)
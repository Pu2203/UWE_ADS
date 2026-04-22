from __future__ import annotations

from datetime import date

from PySide6.QtWidgets import QDialog, QInputDialog, QMessageBox
from sqlalchemy import text

from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.core.session_state import SessionUser
from src.database.session_manager import get_session
from src.services.lease_service import LeaseService
from src.views.lease.lease_form_view import LeaseFormView
from src.views.lease.lease_list_view import LeaseListView


class LeaseController:
	def __init__(self, user: SessionUser) -> None:
		self._user = user
		self._service = LeaseService()
		self._view = LeaseListView()
		self._status_filter: str | None = None
		self._connect_signals()
		self._refresh()

	def get_view(self) -> LeaseListView:
		return self._view

	def _connect_signals(self) -> None:
		self._view.create_requested.connect(self._on_create)
		self._view.activate_requested.connect(self._on_activate)
		self._view.end_requested.connect(self._on_end)

		# Only connect these if they exist in the view (safe for teammates)
		if hasattr(self._view, "terminate_requested"):
			self._view.terminate_requested.connect(self._on_terminate)

		if hasattr(self._view, "refresh_requested"):
			self._view.refresh_requested.connect(self._refresh)

		if hasattr(self._view, "status_filter_changed"):
			self._view.status_filter_changed.connect(self._on_status_filter_changed)

	def _refresh(self) -> None:
		rows = self._service.list_leases(lease_status=self._status_filter)
		self._view.load_data(rows)

	def _load_form_options(self) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
		with get_session() as session:
			tenant_rows = session.execute(
				text(
					"SELECT t.id AS id, "
					"CONCAT(COALESCE(tp.first_name, 'Tenant'), ' ', COALESCE(tp.last_name, ''), ' (#', t.id, ')') AS label "
					"FROM tenant t "
					"LEFT JOIN tenant_profile tp ON tp.tenant_id = t.id "
					"ORDER BY t.id"
				)
			).all()

			apartment_rows = session.execute(
				text(
					"SELECT id, CONCAT(apartment_number, ' (#', id, ')') AS label "
					"FROM apartment "
					"WHERE occupancy_status = 'AVAILABLE' "
					"ORDER BY apartment_number"
				)
			).all()

		tenants = [(int(r.id), str(r.label).strip()) for r in tenant_rows]
		apartments = [(int(r.id), str(r.label).strip()) for r in apartment_rows]
		return tenants, apartments

	def _on_create(self) -> None:
		try:
			tenants, apartments = self._load_form_options()
		except Exception as exc:
			QMessageBox.warning(
				self._view,
				"Cannot Open Lease Form",
				f"Failed to load tenants/apartments.\n{exc}",
			)
			return

		if not tenants:
			QMessageBox.warning(
				self._view,
				"No Tenants",
				"No tenants are available. Create a tenant first.",
			)
			return

		if not apartments:
			QMessageBox.warning(
				self._view,
				"No Apartments",
				"No available apartments found.",
			)
			return

		dialog = LeaseFormView(tenants=tenants, apartments=apartments, parent=self._view)
		if dialog.exec() != QDialog.DialogCode.Accepted:
			return

		data = dialog.get_data()
		try:
			self._service.create_lease(data)
			self._refresh()
			QMessageBox.information(self._view, "Success", "Lease created successfully.")
		except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
			QMessageBox.warning(self._view, "Cannot Create Lease", str(exc))
		except Exception as exc:
			QMessageBox.critical(self._view, "Error", str(exc))

	def _on_activate(self, lease_id: int) -> None:
		try:
			self._service.activate_lease(lease_id)
			self._refresh()
			QMessageBox.information(self._view, "Success", "Lease activated.")
		except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
			QMessageBox.warning(self._view, "Cannot Activate Lease", str(exc))
		except Exception as exc:
			QMessageBox.critical(self._view, "Error", str(exc))

	def _on_end(self, lease_id: int) -> None:
		reply = QMessageBox.question(
			self._view,
			"End Lease",
			"Are you sure you want to end this lease?",
			QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
		)
		if reply != QMessageBox.StandardButton.Yes:
			return

		try:
			self._service.end_lease(lease_id)
			self._refresh()
			QMessageBox.information(self._view, "Success", "Lease ended.")
		except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
			QMessageBox.warning(self._view, "Cannot End Lease", str(exc))
		except Exception as exc:
			QMessageBox.critical(self._view, "Error", str(exc))

	def _on_terminate(self, lease_id: int) -> None:
		try:
			self._service.end_lease(lease_id, terminated=True)
			self._refresh()
			QMessageBox.information(self._view, "Success", "Lease terminated.")
		except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
			QMessageBox.warning(self._view, "Cannot Terminate Lease", str(exc))
		except Exception as exc:
			QMessageBox.critical(self._view, "Error", str(exc))

	def _on_status_filter_changed(self, status: object) -> None:
		self._status_filter = str(status) if status else None
		self._refresh()
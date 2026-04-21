from __future__ import annotations

from PySide6.QtWidgets import QDialog, QMessageBox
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
		self._connect_signals()
		self._refresh()

	def get_view(self) -> LeaseListView:
		return self._view

	def _connect_signals(self) -> None:
		self._view.create_requested.connect(self._on_create)
		self._view.activate_requested.connect(self._on_activate)
		self._view.end_requested.connect(self._on_end)

	def _refresh(self) -> None:
		rows = self._service.list_leases()
		self._view.load_data(rows)

	def _on_create(self) -> None:
		# Keep this lightweight for now: IDs as labels from SQL lookups.
		with get_session() as session:
			tenant_rows = session.execute(
				text(
					"SELECT t.id AS id, CONCAT(tp.first_name, ' ', tp.last_name, ' (#', t.id, ')') AS label "
					"FROM tenant t "
					"LEFT JOIN tenant_profile tp ON tp.tenant_id = t.id "
					"ORDER BY t.id"
				)
			).all()
			apartment_rows = session.execute(
				text(
					"SELECT id, CONCAT(apartment_number, ' (#', id, ')') AS label "
					"FROM apartment WHERE occupancy_status = 'AVAILABLE' ORDER BY apartment_number"
				)
			).all()

		tenants = [(int(r.id), str(r.label)) for r in tenant_rows]
		apartments = [(int(r.id), str(r.label)) for r in apartment_rows]
		dialog = LeaseFormView(tenants=tenants, apartments=apartments, parent=self._view)
		if dialog.exec() == QDialog.DialogCode.Accepted:
			data = dialog.get_data()
			try:
				self._service.create_lease(data)
				self._refresh()
			except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
				QMessageBox.warning(self._view, "Cannot Create Lease", str(exc))
			except Exception as exc:
				QMessageBox.critical(self._view, "Error", str(exc))

	def _on_activate(self, lease_id: int) -> None:
		try:
			self._service.activate_lease(lease_id)
			self._refresh()
		except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
			QMessageBox.warning(self._view, "Cannot Activate Lease", str(exc))
		except Exception as exc:
			QMessageBox.critical(self._view, "Error", str(exc))

	def _on_end(self, lease_id: int) -> None:
		try:
			self._service.end_lease(lease_id)
			self._refresh()
		except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
			QMessageBox.warning(self._view, "Cannot End Lease", str(exc))
		except Exception as exc:
			QMessageBox.critical(self._view, "Error", str(exc))

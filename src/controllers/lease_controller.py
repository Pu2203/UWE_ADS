from __future__ import annotations

from decimal import Decimal

from PySide6.QtWidgets import QDialog, QMessageBox
from sqlalchemy import text

from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.core.session_state import SessionUser
from src.database.session_manager import get_session
from src.services.lease_service import LeaseService
from src.views.lease.lease_add_tenant_view import LeaseAddTenantView
from src.views.lease.lease_detail_view import LeaseDetailView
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
		self._view.add_tenant_requested.connect(self._on_add_tenant)
		self._view.detail_requested.connect(self._on_show_details)
		self._view.activate_requested.connect(self._on_activate)
		self._view.end_requested.connect(self._on_end)
		self._view.terminate_requested.connect(self._on_terminate)
		self._view.refresh_requested.connect(self._refresh)
		self._view.status_filter_changed.connect(self._on_status_filter_changed)

	def _refresh(self) -> None:
		rows = self._service.list_leases(lease_status=self._status_filter)
		tenant_labels, apartment_labels, tenant_counts, lead_tenant_ids = self._fetch_display_maps()
		self._view.load_data(
			rows,
			tenant_labels=tenant_labels,
			apartment_labels=apartment_labels,
			tenant_counts=tenant_counts,
			lead_tenant_ids=lead_tenant_ids,
		)

	def _fetch_display_maps(
		self,
	) -> tuple[dict[int, str], dict[int, str], dict[int, int], dict[int, int]]:
		with get_session() as session:
			tenant_rows = session.execute(
				text(
					"SELECT t.id, "
					"COALESCE(NULLIF(TRIM(CONCAT(COALESCE(tp.first_name, ''), ' ', COALESCE(tp.last_name, ''))), ''), "
					"CONCAT('Tenant #', t.id)) AS label "
					"FROM tenant t "
					"LEFT JOIN tenant_profile tp ON tp.tenant_id = t.id"
				)
			).all()
			apartment_rows = session.execute(
				text(
					"SELECT ap.id, "
					"CONCAT(ap.apartment_number, ' (#', ap.id, ')') AS label "
					"FROM apartment ap"
				)
			).all()
			tenant_count_rows = session.execute(
				text(
					"SELECT lease_id, COUNT(*) AS tenant_count "
					"FROM lease_tenant "
					"GROUP BY lease_id"
				)
			).all()
			lead_tenant_rows = session.execute(
				text(
					"SELECT lease_id, tenant_id "
					"FROM lease_tenant "
					"WHERE is_lead_tenant = TRUE"
				)
			).all()

		tenant_labels = {int(row.id): str(row.label) for row in tenant_rows}
		apartment_labels = {int(row.id): str(row.label) for row in apartment_rows}
		tenant_counts = {int(row.lease_id): int(row.tenant_count) for row in tenant_count_rows}
		lead_tenant_ids = {int(row.lease_id): int(row.tenant_id) for row in lead_tenant_rows}
		return tenant_labels, apartment_labels, tenant_counts, lead_tenant_ids

	def _on_add_tenant(self, lease_id: int) -> None:
		try:
			lease_tenants = self._service.list_lease_tenants(lease_id)
			existing_tenant_ids = {item.tenant_id for item in lease_tenants}
		except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
			QMessageBox.warning(self._view, "Cannot Load Lease Tenants", str(exc))
			return
		except Exception as exc:
			QMessageBox.critical(self._view, "Error", str(exc))
			return

		with get_session() as session:
			tenant_rows = session.execute(
				text(
					"SELECT t.id AS id, "
					"COALESCE(NULLIF(TRIM(CONCAT(COALESCE(tp.first_name, ''), ' ', COALESCE(tp.last_name, ''))), ''), "
					"CONCAT('Tenant #', t.id)) AS label "
					"FROM tenant t "
					"LEFT JOIN tenant_profile tp ON tp.tenant_id = t.id "
					"WHERE t.status = 'ACTIVE' "
					"ORDER BY t.id"
				)
			).all()

		tenant_options = [
			(int(row.id), f"{str(row.label)} (#{int(row.id)})")
			for row in tenant_rows
			if int(row.id) not in existing_tenant_ids
		]
		if not tenant_options:
			QMessageBox.information(
				self._view,
				"No Available Tenant",
				"No additional active tenant is available for this lease.",
			)
			return

		dialog = LeaseAddTenantView(tenants=tenant_options, parent=self._view)
		if dialog.exec() != QDialog.DialogCode.Accepted:
			return

		tenant_id, rent_share, as_lead_tenant = dialog.get_data()
		try:
			self._service.add_tenant_to_lease(
				lease_id=lease_id,
				tenant_id=tenant_id,
				rent_share=rent_share,
				as_lead_tenant=as_lead_tenant,
			)
			self._refresh()
		except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
			QMessageBox.warning(self._view, "Cannot Add Tenant", str(exc))
		except Exception as exc:
			QMessageBox.critical(self._view, "Error", str(exc))

	def _on_show_details(self, lease_id: int) -> None:
		try:
			lease = self._service.get_lease_by_id(lease_id)
			if lease is None:
				QMessageBox.warning(self._view, "Lease Not Found", f"Lease {lease_id} was not found.")
				return
			tenant_rows = self._service.list_lease_tenants(lease_id)
			tenant_labels, apartment_labels, _, _ = self._fetch_display_maps()
			dialog = LeaseDetailView(
				lease=lease,
				apartment_label=apartment_labels.get(
					lease.apartment_id,
					f"Apartment #{lease.apartment_id}",
				),
				tenant_rows=tenant_rows,
				tenant_labels=tenant_labels,
				parent=self._view,
			)
			dialog.terminate_tenant_requested.connect(
				lambda selected_lease_id, tenant_id, current_dialog=dialog: (
					self._on_terminate_tenant_from_joint_lease(
						dialog=current_dialog,
						lease_id=selected_lease_id,
						tenant_id=tenant_id,
					)
				)
			)
			dialog.exec()
		except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
			QMessageBox.warning(self._view, "Cannot Load Lease Details", str(exc))
		except Exception as exc:
			QMessageBox.critical(self._view, "Error", str(exc))

	def _on_terminate_tenant_from_joint_lease(
		self,
		dialog: QDialog,
		lease_id: int,
		tenant_id: int,
	) -> None:
		confirm = QMessageBox.question(
			dialog,
			"Terminate Tenant",
			f"Remove tenant #{tenant_id} from lease #{lease_id} now?",
			QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
		)
		if confirm != QMessageBox.StandardButton.Yes:
			return
		try:
			self._service.terminate_tenant_from_joint_lease(
				lease_id=lease_id,
				tenant_id=tenant_id,
			)
			QMessageBox.information(
				dialog,
				"Tenant Terminated",
				"Tenant has been removed from this joint lease.",
			)
			dialog.accept()
			self._refresh()
		except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
			QMessageBox.warning(dialog, "Cannot Terminate Tenant", str(exc))
		except Exception as exc:
			QMessageBox.critical(dialog, "Error", str(exc))

	def _on_create(self) -> None:
		with get_session() as session:
			tenant_rows = session.execute(
				text(
					"SELECT "
					"t.id AS id, "
					"CONCAT("
					"COALESCE(NULLIF(TRIM(CONCAT(COALESCE(tp.first_name, ''), ' ', COALESCE(tp.last_name, ''))), ''), CONCAT('Tenant #', t.id)), "
					"' (#', t.id, ')'"
					") AS label "
					"FROM tenant t "
					"LEFT JOIN tenant_profile tp ON tp.tenant_id = t.id "
					"LEFT JOIN ("
					"SELECT DISTINCT active_tenants.tenant_id "
					"FROM ("
					"SELECT la.tenant_id AS tenant_id "
					"FROM lease_agreement la "
					"WHERE la.lease_status = 'ACTIVE' "
					"UNION "
					"SELECT lt.tenant_id AS tenant_id "
					"FROM lease_agreement la "
					"JOIN lease_tenant lt ON lt.lease_id = la.id "
					"WHERE la.lease_status = 'ACTIVE'"
					") active_tenants"
					") assigned ON assigned.tenant_id = t.id "
					"WHERE t.status = 'ACTIVE' "
					"AND assigned.tenant_id IS NULL "
					"ORDER BY COALESCE(tp.first_name, ''), COALESCE(tp.last_name, ''), t.id"
				)
			).all()
			apartment_rows = session.execute(
				text(
					"SELECT ap.id, "
					"CONCAT(ap.apartment_number, ' (#', ap.id, ') - Slots: ', "
					"GREATEST(ap.max_tenants - COALESCE(cap.assigned_tenants, 0), 0)) AS label, "
					"ap.monthly_rent "
					"FROM apartment ap "
					"LEFT JOIN ("
					"SELECT x.apartment_id, SUM(x.assigned_tenants) AS assigned_tenants "
					"FROM ("
					"SELECT la.apartment_id, COUNT(lt.id) AS assigned_tenants "
					"FROM lease_agreement la "
					"JOIN lease_tenant lt ON lt.lease_id = la.id "
					"WHERE la.lease_status IN ('ACTIVE', 'PENDING') "
					"GROUP BY la.apartment_id "
					"UNION ALL "
					"SELECT la.apartment_id, COUNT(*) AS assigned_tenants "
					"FROM lease_agreement la "
					"WHERE la.lease_status IN ('ACTIVE', 'PENDING') "
					"AND NOT EXISTS (SELECT 1 FROM lease_tenant lt2 WHERE lt2.lease_id = la.id) "
					"GROUP BY la.apartment_id"
					") x "
					"GROUP BY x.apartment_id"
					") cap ON cap.apartment_id = ap.id "
					"WHERE ap.occupancy_status = 'AVAILABLE' "
					"AND ap.max_tenants > COALESCE(cap.assigned_tenants, 0) "
					"ORDER BY ap.apartment_number"
				)
			).all()

		tenants = [(int(r.id), str(r.label)) for r in tenant_rows]
		apartments = [
			(int(r.id), str(r.label), Decimal(str(r.monthly_rent)))
			for r in apartment_rows
		]
		if not tenants:
			QMessageBox.information(
				self._view,
				"No Eligible Tenant",
				"No active tenant is currently eligible for creating a new lease.",
			)
			return
		if not apartments:
			QMessageBox.information(
				self._view,
				"No Available Apartment",
				"No apartment currently has available tenancy slots.",
			)
			return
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

	def _on_terminate(self, lease_id: int) -> None:
		confirm = QMessageBox.question(
			self._view,
			"Terminate Lease",
			"Terminate this lease immediately?",
			QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
		)
		if confirm != QMessageBox.StandardButton.Yes:
			return
		try:
			self._service.end_lease(lease_id, terminated=True)
			self._refresh()
		except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
			QMessageBox.warning(self._view, "Cannot Terminate Lease", str(exc))
		except Exception as exc:
			QMessageBox.critical(self._view, "Error", str(exc))

	def _on_status_filter_changed(self, status: object) -> None:
		self._status_filter = str(status) if status else None
		self._refresh()

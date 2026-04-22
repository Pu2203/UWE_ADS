from __future__ import annotations

from decimal import Decimal

from PySide6.QtWidgets import QDialog, QInputDialog, QMessageBox

from src.core.exceptions import NotFoundError, OperationNotAllowedError, ValidationError
from src.core.session_state import SessionUser
from src.services.maintenance_service import MaintenanceService
from src.services.maintenance_service import ResolveMaintenanceData
from src.views.maintenance.maintenance_form_view import MaintenanceFormView
from src.views.maintenance.maintenance_list_view import MaintenanceListView
from src.views.maintenance.maintenance_schedule_view import MaintenanceScheduleView


class MaintenanceController:
    def __init__(self, user: SessionUser) -> None:
        self._user = user
        self._service = MaintenanceService()
        self._view = MaintenanceListView()
        self._connect_signals()
        self._refresh()

    def get_view(self) -> MaintenanceListView:
        return self._view

    def _connect_signals(self) -> None:
        self._view.refresh_requested.connect(self._refresh)
        self._view.request_selected.connect(self._on_request_selected)
        self._view.create_requested.connect(self._on_create)
        self._view.schedule_requested.connect(self._on_schedule)
        self._view.start_work_requested.connect(self._on_start_work)
        self._view.complete_work_requested.connect(self._on_complete_work)
        self._view.add_work_log_requested.connect(self._on_add_work_log)
        self._view.resolve_requested.connect(self._on_resolve)
        self._view.close_requested.connect(self._on_close)

    def _refresh(self) -> None:
        rows = self._service.list_requests(
            user_role=self._user.role,
            user_office_id=self._user.office_id,
        )
        self._view.load_requests(rows)
        selected_request = self._view.selected_request_id()
        if selected_request is None:
            self._view.load_work_orders([])
            return
        self._view.load_work_orders(
            self._service.list_work_orders(
                selected_request,
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
        )

    def _on_request_selected(self, request_id: object) -> None:
        if request_id is None:
            self._view.load_work_orders([])
            return
        self._view.load_work_orders(
            self._service.list_work_orders(
                int(request_id),
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
        )

    def _on_create(self) -> None:
        try:
            apartments = [
                (item.id, item.label)
                for item in self._service.list_apartment_options(
                    user_role=self._user.role,
                    user_office_id=self._user.office_id,
                )
            ]
            tenants = [
                (item.id, item.label)
                for item in self._service.list_tenant_options(
                    user_role=self._user.role,
                    user_office_id=self._user.office_id,
                )
            ]
        except Exception as exc:
            QMessageBox.warning(
                self._view,
                "Cannot Open Request Form",
                f"Failed to load required options for the form.\n{exc}",
            )
            return

        if not apartments:
            QMessageBox.warning(
                self._view,
                "No Apartments",
                "No apartments are available. Create an apartment before reporting maintenance.",
            )
            return

        dialog = MaintenanceFormView(
            apartments=apartments,
            tenants=tenants,
            parent=self._view,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        data = dialog.get_data()
        try:
            self._service.create_request(
                data,
                user_role=self._user.role,
                user_office_id=self._user.office_id,
                reporter_account_id=self._user.id,
            )
            self._refresh()
            QMessageBox.information(self._view, "Request Created", "Maintenance request created successfully.")
        except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Create Request", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_schedule(self, request_id: int) -> None:
        try:
            staff_options = [
                (item.id, item.label)
                for item in self._service.list_staff_options(
                    user_role=self._user.role,
                    user_office_id=self._user.office_id,
                )
            ]
        except Exception as exc:
            QMessageBox.warning(
                self._view,
                "Cannot Load Staff",
                f"Failed to load maintenance staff.\n{exc}",
            )
            return

        if not staff_options:
            QMessageBox.warning(
                self._view,
                "No Staff",
                "No active maintenance staff are available for assignment.",
            )
            return

        dialog = MaintenanceScheduleView(request_id=request_id, staff=staff_options, parent=self._view)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        data = dialog.get_data()
        try:
            self._service.schedule_request(
                data,
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            self._refresh()
            QMessageBox.information(self._view, "Request Scheduled", "Maintenance request scheduled successfully.")
        except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Schedule Request", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_start_work(self, work_order_id: int) -> None:
        try:
            self._service.start_work_order(
                work_order_id,
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            self._refresh()
            QMessageBox.information(self._view, "Work Started", "Work order started successfully.")
        except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Start Work", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_complete_work(self, work_order_id: int) -> None:
        try:
            self._service.complete_work_order(
                work_order_id,
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            self._refresh()
            QMessageBox.information(self._view, "Work Completed", "Work order marked as done.")
        except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Complete Work", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_add_work_log(self, work_order_id: int) -> None:
        minutes, ok = QInputDialog.getInt(
            self._view,
            "Add Work Log",
            "Minutes spent:",
            value=30,
            minValue=1,
            maxValue=24 * 60,
        )
        if not ok:
            return

        notes, _ = QInputDialog.getText(
            self._view,
            "Add Work Log",
            "Notes (optional):",
        )

        try:
            self._service.add_work_log_for_minutes(
                work_order_id=work_order_id,
                minutes=minutes,
                notes=notes,
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            self._refresh()
            QMessageBox.information(self._view, "Work Log Added", "Work log added successfully.")
        except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Add Work Log", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_resolve(self, request_id: int) -> None:
        resolved_cost, ok_cost = QInputDialog.getDouble(
            self._view,
            "Resolve Request",
            "Resolved cost:",
            value=0.00,
            minValue=0.0,
            maxValue=1_000_000.0,
            decimals=2,
        )
        if not ok_cost:
            return

        hours, ok_hours = QInputDialog.getDouble(
            self._view,
            "Resolve Request",
            "Time taken hours:",
            value=1.0,
            minValue=0.0,
            maxValue=10_000.0,
            decimals=2,
        )
        if not ok_hours:
            return

        try:
            self._service.resolve_request(
                ResolveMaintenanceData(
                    request_id=request_id,
                    resolved_cost=Decimal(str(resolved_cost)),
                    time_taken_hours=Decimal(str(hours)),
                ),
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            self._refresh()
            QMessageBox.information(self._view, "Request Resolved", "Maintenance request resolved successfully.")
        except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Resolve Request", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_close(self, request_id: int) -> None:
        try:
            self._service.close_request(
                request_id,
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            self._refresh()
            QMessageBox.information(self._view, "Request Closed", "Maintenance request closed successfully.")
        except (NotFoundError, ValidationError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Close Request", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

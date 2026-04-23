from __future__ import annotations

from PySide6.QtWidgets import QDialog, QMessageBox

from src.core.exceptions import DuplicateError, NotFoundError, OperationNotAllowedError, ValidationError
from src.core.session_state import SessionUser
from src.services.tenant_service import TenantService
from src.views.tenent.tenant_detail_view import TenantDetailView
from src.views.tenent.tenant_form_view import TenantFormView
from src.views.tenent.tenant_list_view import TenantListView


class TenantController:
    def __init__(self, user: SessionUser) -> None:
        self._user = user
        self._service = TenantService()
        self._view = TenantListView()
        self._connect_signals()
        self._refresh()

    def get_view(self) -> TenantListView:
        return self._view

    def _connect_signals(self) -> None:
        self._view.add_requested.connect(self._on_add)
        self._view.view_requested.connect(self._on_view)
        self._view.edit_requested.connect(self._on_edit)
        self._view.deactivate_requested.connect(self._on_deactivate)
        self._view.reactivate_requested.connect(self._on_reactivate)
        self._view.blacklist_requested.connect(self._on_blacklist)
        self._view.filter_changed.connect(self._on_filter)

    def _refresh(
        self,
        search: str = "",
        status: str | None = None,
    ) -> None:
        rows = self._service.list_tenants(
            search=search or None,
            status=status,
            user_role=self._user.role,
            user_office_id=self._user.office_id,
        )
        self._view.load_data(rows)
        self._view.set_permissions(
            can_manage=self._service.can_manage_tenants(self._user.role),
            can_blacklist=self._service.can_blacklist_tenants(self._user.role),
        )

    def _on_filter(self, search: str, status: object) -> None:
        self._refresh(search=search, status=status if isinstance(status, str) else None)

    def _on_add(self) -> None:
        dialog = TenantFormView(
            allow_status_edit=False,
            allow_blacklist_status=False,
            parent=self._view,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        try:
            self._service.create_tenant(
                dialog.get_data(),
                user_role=self._user.role,
                user_office_id=self._user.office_id,
                creator_account_id=self._user.id,
            )
            self._refresh()
        except (ValidationError, DuplicateError, NotFoundError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Create Tenant", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_view(self, tenant_id: int) -> None:
        try:
            tenant = self._service.get_tenant(
                tenant_id,
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
        except (NotFoundError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Open Tenant", str(exc))
            return

        dialog = TenantDetailView(tenant=tenant, parent=self._view)
        dialog.exec()

    def _on_edit(self, tenant_id: int) -> None:
        if not self._service.can_manage_tenants(self._user.role):
            QMessageBox.warning(self._view, "Access Denied", "You are not allowed to edit tenants.")
            return

        try:
            tenant = self._service.get_tenant(
                tenant_id,
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
        except (NotFoundError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Edit Tenant", str(exc))
            return

        dialog = TenantFormView(
            tenant=tenant,
            allow_status_edit=True,
            allow_blacklist_status=self._service.can_blacklist_tenants(self._user.role),
            parent=self._view,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        try:
            self._service.update_tenant(
                tenant_id=tenant_id,
                data=dialog.get_data(),
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            self._refresh()
        except (ValidationError, DuplicateError, NotFoundError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Update Tenant", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_deactivate(self, tenant_id: int) -> None:
        try:
            self._service.deactivate_tenant(
                tenant_id,
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            self._refresh()
        except (ValidationError, NotFoundError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Deactivate Tenant", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_reactivate(self, tenant_id: int) -> None:
        try:
            self._service.reactivate_tenant(
                tenant_id,
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            self._refresh()
        except (ValidationError, NotFoundError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Reactivate Tenant", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_blacklist(self, tenant_id: int) -> None:
        if not self._service.can_blacklist_tenants(self._user.role):
            QMessageBox.warning(
                self._view,
                "Access Denied",
                "Only Admin or Manager can blacklist tenants.",
            )
            return

        confirm = QMessageBox.question(
            self._view,
            "Blacklist Tenant",
            "Are you sure you want to blacklist this tenant?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            self._service.blacklist_tenant(
                tenant_id,
                user_role=self._user.role,
                user_office_id=self._user.office_id,
            )
            self._refresh()
        except (ValidationError, NotFoundError, OperationNotAllowedError) as exc:
            QMessageBox.warning(self._view, "Cannot Blacklist Tenant", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

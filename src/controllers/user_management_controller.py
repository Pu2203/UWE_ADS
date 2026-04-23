"""Author: Quang - 25037726"""

from __future__ import annotations

from PySide6.QtWidgets import QDialog, QInputDialog, QMessageBox

from src.core.exceptions import NotFoundError
from src.core.exceptions import OperationNotAllowedError
from src.core.exceptions import ValidationError
from src.core.session_state import SessionUser
from src.services.user_service import UserService
from src.services.audit_service import AuditService  # Added Audit Service!
from src.views.user_management_view import OfficeEditDialog
from src.views.user_management_view import OfficeCreateDialog
from src.views.user_management_view import UserManagementView
from src.views.user_management_view import UserProfileEditDialog


class UserManagementController:
    def __init__(self, user: SessionUser) -> None:
        self._user = user
        self._service = UserService()
        self._view = UserManagementView()
        self._view.set_edit_office_enabled((self._user.role or "").strip().lower() == "manager")
        self._connect_signals()
        self._refresh()

    def get_view(self) -> UserManagementView:
        return self._view

    def _connect_signals(self) -> None:
        self._view.refresh_requested.connect(self._refresh)
        self._view.add_office_requested.connect(self._on_add_office)
        self._view.edit_office_requested.connect(self._on_edit_office)
        self._view.edit_requested.connect(self._on_edit_profile)
        self._view.assign_role_requested.connect(self._on_assign_role)
        self._view.delete_requested.connect(self._on_delete_account)
        self._view.approve_requested.connect(self._on_approve_account)
        self._view.issue_temporary_password_requested.connect(self._on_issue_temporary_password)

    def _refresh(self) -> None:
        try:
            users = self._service.list_users(
                actor_role=self._user.role,
                actor_office_id=self._user.office_id,
            )
            self._view.load_users(users)
        except OperationNotAllowedError as exc:
            QMessageBox.warning(self._view, "Access Denied", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_edit_profile(self, account_id: int) -> None:
        try:
            user = self._service.get_user(
                actor_role=self._user.role,
                account_id=account_id,
                actor_office_id=self._user.office_id,
            )
            offices = self._service.list_offices(
                actor_role=self._user.role,
                actor_office_id=self._user.office_id,
            )
        except (NotFoundError, OperationNotAllowedError, ValidationError) as exc:
            QMessageBox.warning(self._view, "Cannot Edit Profile", str(exc))
            return
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))
            return

        dialog = UserProfileEditDialog(user=user, offices=offices, parent=self._view)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self._service.update_user_profile(
                actor_role=self._user.role,
                data=dialog.get_data(),
                actor_office_id=self._user.office_id,
            )
            self._refresh()
        except (NotFoundError, OperationNotAllowedError, ValidationError) as exc:
            QMessageBox.warning(self._view, "Cannot Update Profile", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_assign_role(self, account_id: int) -> None:
        try:
            target_user = self._service.get_user(
                actor_role=self._user.role,
                account_id=account_id,
                actor_office_id=self._user.office_id,
            )
            role_options = self._service.list_roles(actor_role=self._user.role)
        except (NotFoundError, OperationNotAllowedError, ValidationError) as exc:
            QMessageBox.warning(self._view, "Cannot Assign Role", str(exc))
            return
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))
            return

        if not role_options:
            QMessageBox.warning(self._view, "Cannot Assign Role", "No assignable roles are available.")
            return

        labels = [f"{item.name} ({item.code})" for item in role_options]
        selected_label, ok = QInputDialog.getItem(
            self._view,
            "Assign Role",
            f"Assign role for {target_user.username}:",
            labels,
            editable=False,
        )
        if not ok:
            return
        selected_index = labels.index(selected_label)
        selected_role_code = role_options[selected_index].code
        try:
            business_email = self._service.assign_role(
                actor_role=self._user.role,
                account_id=account_id,
                role_code=selected_role_code,
                actor_office_id=self._user.office_id,
            )
            self._refresh()
            QMessageBox.information(
                self._view,
                "Role Assigned",
                f"The role was assigned successfully.\n\nBusiness email: {business_email}",
            )
            AuditService.log_action("ASSIGN_ROLE", "account", account_id, f"Assigned role {selected_role_code}")
        except (NotFoundError, OperationNotAllowedError, ValidationError) as exc:
            QMessageBox.warning(self._view, "Cannot Assign Role", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_approve_account(self, account_id: int) -> None:
        confirm = QMessageBox.question(
            self._view,
            "Approve Account",
            "Approve this account so the user can log in?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            self._service.approve_account(
                actor_role=self._user.role,
                account_id=account_id,
                actor_office_id=self._user.office_id,
            )
            self._refresh()
            # AUDIT LOG HOOK:
            AuditService.log_action("APPROVE_ACCOUNT", "account", account_id, "Approved user account")
        except (NotFoundError, OperationNotAllowedError, ValidationError) as exc:
            QMessageBox.warning(self._view, "Cannot Approve Account", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_delete_account(self, account_id: int) -> None:
        confirm = QMessageBox.question(
            self._view,
            "Delete Account",
            "Delete this account permanently? This action cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            self._service.delete_account(
                actor_role=self._user.role,
                account_id=account_id,
                actor_office_id=self._user.office_id,
            )
            self._refresh()
        except (NotFoundError, OperationNotAllowedError, ValidationError) as exc:
            QMessageBox.warning(self._view, "Cannot Delete Account", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_add_office(self) -> None:
        dialog = OfficeCreateDialog(parent=self._view)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self._service.add_office(actor_role=self._user.role, data=dialog.get_data())
            self._refresh()
        except (NotFoundError, OperationNotAllowedError, ValidationError) as exc:
            QMessageBox.warning(self._view, "Cannot Add Office", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_edit_office(self) -> None:
        try:
            offices = self._service.list_office_details(actor_role=self._user.role)
        except (NotFoundError, OperationNotAllowedError, ValidationError) as exc:
            QMessageBox.warning(self._view, "Cannot Edit Office", str(exc))
            return
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))
            return

        if not offices:
            QMessageBox.information(self._view, "Edit Office", "No offices available to edit.")
            return

        dialog = OfficeEditDialog(offices=offices, parent=self._view)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        try:
            self._service.update_office(actor_role=self._user.role, data=dialog.get_data())
            self._refresh()
        except (NotFoundError, OperationNotAllowedError, ValidationError) as exc:
            QMessageBox.warning(self._view, "Cannot Update Office", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

    def _on_issue_temporary_password(self, account_id: int) -> None:
        confirm = QMessageBox.question(
            self._view,
            "Issue Temporary Password",
            "Issue a new temporary password for this user?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            temporary_password = self._service.issue_temporary_password(
                actor_role=self._user.role,
                account_id=account_id,
                actor_office_id=self._user.office_id,
            )
            self._refresh()
            QMessageBox.information(
                self._view,
                "Temporary Password Issued",
                "Share this temporary password with the user now:\n\n"
                f"{temporary_password}\n\n"
                "Ask them to change it immediately after signing in.",
            )
        except (NotFoundError, OperationNotAllowedError, ValidationError) as exc:
            QMessageBox.warning(self._view, "Cannot Issue Temporary Password", str(exc))
        except Exception as exc:
            QMessageBox.critical(self._view, "Error", str(exc))

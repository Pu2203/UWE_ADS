
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from src.controllers.login_controller import LoginController
from src.core.session_state import SessionUser
from src.core.exceptions import NotFoundError, ValidationError
from src.services.auth_service import AuthService
from src.views.user_settings_view import ChangePasswordDialog
from src.views.user_settings_view import UserSettingsView


class MainWindow(QMainWindow):
    def __init__(self, title: str, user: SessionUser, auth_service: AuthService) -> None:
        super().__init__()
        self._user = user
        self._auth_service = auth_service
        self._current_screen = "Dashboard"
        self._screen_widgets: dict[str, QWidget] = {}
        self._controllers: dict[str, object] = {}
        self.setWindowTitle(title)
        self.resize(1200, 800)
        self._build_ui()
        self._build_menu_bar()
        self._populate_navigation()
        
    def _build_menu_bar(self) -> None:
        menu = self.menuBar().addMenu("Session")
        logout_action = QAction("Logout", self)
        logout_action.triggered.connect(self._on_logout)
        menu.addAction(logout_action)
        
    def _build_ui(self) -> None:
        splitter = QSplitter(Qt.Orientation.Horizontal)
        sidebar_widget = QWidget()
        sidebar_layout = QVBoxLayout(sidebar_widget)
        sidebar_layout.setContentsMargins(12, 12, 12, 12)
        sidebar_layout.setSpacing(8)
        sidebar_title = QLabel("Navigation")
        sidebar_title.setObjectName("sidebar_title")
        
        self._sidebar_menu = QListWidget()
        self._sidebar_menu.itemClicked.connect(self._on_screen_clicked)
        
        sidebar_layout.addWidget(sidebar_title)
        sidebar_layout.addWidget(self._sidebar_menu)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        self._content_stack = QStackedWidget()
        content_layout.addWidget(self._content_stack)
        
        splitter.addWidget(sidebar_widget)
        splitter.addWidget(content_widget)
        splitter.setSizes([280, 920])
        
        self.setCentralWidget(splitter)
        status = QStatusBar(self)
        status.showMessage(
            f"Logged in as {self._user.username} ({self._user.role})"
        )
        
        self.setStatusBar(status)
        
    def _populate_navigation(self) -> None:
        self._sidebar_menu.clear()
        for screen in self._auth_service.get_allowed_screens(self._user):
            self._sidebar_menu.addItem(screen)
            
        if self._sidebar_menu.count() > 0:
            self._sidebar_menu.setCurrentRow(0)
            self._show_screen(self._sidebar_menu.item(0).text())
            
    def _on_screen_clicked(self, item: QListWidgetItem) -> None:
        screen = item.text()
        if not self._auth_service.can_access_screen(
            self._user,
            screen,
            target_office_id=self._user.office_id,
        ):
            QMessageBox.warning(self, "Access Denied", f"You are not allowed to access '{screen}'.")
            return
        self._show_screen(screen)
    
    def _show_screen(self, screen: str) -> None:
        self._current_screen = screen
        if screen not in self._screen_widgets:
            widget = self._create_screen_widget(screen)
            self._content_stack.addWidget(widget)
            self._screen_widgets[screen] = widget
        self._content_stack.setCurrentWidget(self._screen_widgets[screen])

    def _create_screen_widget(self, screen: str) -> QWidget:
        if screen == "Dashboard":
            from src.views.dashboard_view import DashboardView
            return DashboardView()
            
        # --- ADD THIS NEW BLOCK FOR REPORTS ---
        if screen == "Reports":
            from PySide6.QtWidgets import QTabWidget
            from src.views.reports.occupancy_report_view import OccupancyReportView
            from src.views.reports.finance_report_view import FinanceReportView
            from src.views.reports.maintenance_cost_report_view import MaintenanceCostReportView
            
            reports_tab = QTabWidget()
            reports_tab.addTab(OccupancyReportView(), "Occupancy Report")
            reports_tab.addTab(FinanceReportView(), "Financial Report")
            reports_tab.addTab(MaintenanceCostReportView(), "Maintenance Cost Report")
            return reports_tab
        if screen == "User Settings":
            profile = self._auth_service.get_user_settings_profile(self._user.id)
            if profile is None:
                placeholder = QLabel("Unable to load User Settings")
                placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
                return placeholder
            user_settings_view = UserSettingsView(profile=profile)
            user_settings_view.refresh_requested.connect(self._refresh_user_settings_view)
            user_settings_view.change_password_requested.connect(self._on_change_password_requested)
            return user_settings_view
        if screen == "User Management":
            from src.controllers.user_management_controller import UserManagementController
            ctrl = UserManagementController(user=self._user)
            self._controllers["User Management"] = ctrl
            return ctrl.get_view()
        if screen == "Apartments":
            from src.controllers.apartment_controller import ApartmentController
            ctrl = ApartmentController(user=self._user)
            self._controllers["Apartments"] = ctrl
            return ctrl.get_view()        
        if screen == "Tenants":
            from src.controllers.tenant_controller import TenantController
            ctrl = TenantController(user=self._user)
            self._controllers["Tenants"] = ctrl
            return ctrl.get_view()
        if screen == "Complaints":
            from src.controllers.complaint_controller import ComplaintController
            ctrl = ComplaintController(user=self._user)
            self._controllers["Complaints"] = ctrl
            return ctrl.get_view()
        if screen == "Leases":
            from src.controllers.lease_controller import LeaseController
            ctrl = LeaseController(user=self._user)
            self._controllers["Leases"] = ctrl
            return ctrl.get_view()
        if screen == "Maintenance":
            from src.controllers.maintenance_controller import MaintenanceController
            ctrl = MaintenanceController(user=self._user)
            self._controllers["Maintenance"] = ctrl
            return ctrl.get_view()
        placeholder = QLabel(f"{screen}\n\nComing soon")
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return placeholder
    
    def _on_logout(self) -> None:
        confirm = QMessageBox.question(
            self,
            "Logout",
            "Are you sure you want to logout?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        self._auth_service.logout()
        self.hide()

        login_controller = LoginController(auth_service=self._auth_service)
        authenticated_user = login_controller.run_login(app_name=self.windowTitle())
        if authenticated_user is None:
            self.close()
            return

        self._switch_user(authenticated_user)
        self.show()
        self.raise_()
        self.activateWindow()

    def _switch_user(self, user: SessionUser) -> None:
        self._user = user
        self._current_screen = "Dashboard"

        self._screen_widgets.clear()
        self._controllers.clear()
        while self._content_stack.count() > 0:
            widget = self._content_stack.widget(0)
            self._content_stack.removeWidget(widget)
            widget.deleteLater()

        if self.statusBar() is not None:
            self.statusBar().showMessage(f"Logged in as {self._user.username} ({self._user.role})")

        self._populate_navigation()

    def _refresh_user_settings_view(self) -> None:
        if "User Settings" not in self._screen_widgets:
            return
        widget = self._screen_widgets["User Settings"]
        if not isinstance(widget, UserSettingsView):
            return
        profile = self._auth_service.get_user_settings_profile(self._user.id)
        if profile is None:
            QMessageBox.warning(self, "User Settings", "Unable to load user settings.")
            return
        widget.set_profile(profile)

    def _on_change_password_requested(self) -> None:
        dialog = ChangePasswordDialog(self)
        if dialog.exec() != ChangePasswordDialog.DialogCode.Accepted:
            return

        current_password, new_password = dialog.get_data()
        try:
            self._auth_service.change_password(
                account_id=self._user.id,
                current_password=current_password,
                new_password=new_password,
            )
            QMessageBox.information(self, "Password Updated", "Your password has been changed successfully.")
        except (ValidationError, NotFoundError) as exc:
            QMessageBox.warning(self, "Cannot Change Password", str(exc))
        except Exception as exc:
            QMessageBox.critical(self, "Error", str(exc))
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

from src.core.session_state import SessionUser
from src.services.auth_service import AuthService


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
        placeholder = QLabel(f"{screen}\n\nComing soon")
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return placeholder
    
    def _on_logout(self) -> None:
        self._auth_service.logout()
        self.close()

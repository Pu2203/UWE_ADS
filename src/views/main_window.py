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
        self.setWindowTitle(title)
        self.resize(1200, 800)
        self._build_ui()
        self._build_menu_bar()
        self._populate_navigation()
        self._update_content("Dashboard")
        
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
        content_layout.setContentsMargins(16, 16, 16, 16)
        self._placeholder = QLabel("Main content area placeholder")
        self._placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content_layout.addWidget(self._placeholder)
        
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
        self._update_content(screen)
    
    def _update_content(self, screen: str) -> None:
        self._current_screen = screen
        location_hint = self._user.office_name or "No office assigned"
        self._placeholder.setText(
            f"{screen} screen\nRole: {self._user.role}\nLocation scope: {location_hint}"
        )
    def _on_logout(self) -> None:
        self._auth_service.logout()
        self.close()

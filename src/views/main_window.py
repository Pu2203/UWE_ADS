from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
	QLabel,
	QListWidget,
	QMainWindow,
	QSplitter,
	QVBoxLayout,
	QWidget,
)


class MainWindow(QMainWindow):
	def __init__(self, title: str) -> None:
		super().__init__()
		self.setWindowTitle(title)
		self.resize(1200, 800)
		self._build_ui()

	def _build_ui(self) -> None:
		splitter = QSplitter(Qt.Orientation.Horizontal)

		sidebar_widget = QWidget()
		sidebar_layout = QVBoxLayout(sidebar_widget)
		sidebar_layout.setContentsMargins(12, 12, 12, 12)
		sidebar_layout.setSpacing(8)

		sidebar_title = QLabel("Navigation")
		sidebar_title.setObjectName("sidebar_title")

		sidebar_menu = QListWidget()
		sidebar_menu.addItems(
			[
				"Dashboard",
				"Tenants",
				"Apartments",
				"Leases",
				"Payments",
				"Maintenance",
				"Reports",
			]
		)

		sidebar_layout.addWidget(sidebar_title)
		sidebar_layout.addWidget(sidebar_menu)

		content_widget = QWidget()
		content_layout = QVBoxLayout(content_widget)
		content_layout.setContentsMargins(16, 16, 16, 16)
		placeholder = QLabel("Main content area placeholder")
		placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
		content_layout.addWidget(placeholder)

		splitter.addWidget(sidebar_widget)
		splitter.addWidget(content_widget)
		splitter.setSizes([280, 920])

		self.setCentralWidget(splitter)

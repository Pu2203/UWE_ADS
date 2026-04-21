from __future__ import annotations

from datetime import datetime


class Notification:
	def __init__(
		self,
		notification_id: str,
		message: str,
		notification_type: str,
		date_created: datetime,
		is_read: bool = False,
	) -> None:
		self._notification_id = notification_id
		self._message = message
		self._notification_type = notification_type
		self._date_created = date_created
		self._is_read = is_read

	def send_to_tenant(self, tenant_id: int) -> None:
		_ = tenant_id

	def send_to_employee(self, employee_id: int) -> None:
		_ = employee_id

	def mark_as_read(self) -> None:
		self._is_read = True

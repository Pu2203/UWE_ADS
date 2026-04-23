"""Author: Quang - 25037726"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.core.enums import ApartmentStatus
from src.core.enums import ApartmentType
from src.core.security import hash_password
from src.core.security import verify_password
from src.core.session_state import SessionState
from src.core.session_state import SessionUser


def test_hash_and_verify_password_roundtrip():
	hashed = hash_password("secure-pass")

	assert hashed != "secure-pass"
	assert verify_password("secure-pass", hashed) is True
	assert verify_password("wrong", hashed) is False


def test_hash_password_rejects_empty_input():
	with pytest.raises(ValueError):
		hash_password("")


def test_verify_password_handles_empty_values():
	assert verify_password("", "abc") is False
	assert verify_password("abc", "") is False


def test_session_state_set_get_and_clear():
	state = SessionState()
	user = SessionUser(
		id=1,
		username="alice",
		role="admin",
		office_id=3,
		office_name="Bristol Office",
		city_name="Bristol",
		logged_in_at=datetime.now(timezone.utc),
	)

	assert state.is_authenticated() is False
	assert state.get_current_user() is None

	state.set_current_user(user)

	assert state.is_authenticated() is True
	assert state.get_current_user() == user

	state.clear()

	assert state.is_authenticated() is False
	assert state.get_current_user() is None


def test_apartment_status_labels():
	assert ApartmentStatus.AVAILABLE.label == "Available"
	assert ApartmentStatus.OCCUPIED.label == "Occupied"
	assert ApartmentStatus.MAINTENANCE.label == "Under Maintenance"
	assert ApartmentStatus.INACTIVE.label == "Inactive"


def test_apartment_type_labels():
	assert ApartmentType.STUDIO.label == "Studio"
	assert ApartmentType.ONE_BED.label == "1 Bedroom"
	assert ApartmentType.TWO_BED.label == "2 Bedrooms"
	assert ApartmentType.THREE_BED.label == "3 Bedrooms"
	assert ApartmentType.PENTHOUSE.label == "Penthouse"

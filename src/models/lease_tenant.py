from __future__ import annotations

from decimal import Decimal


class LeaseTenant:
    def __init__(
        self,
        lease_tenant_id: int,
        lease_id: int,
        tenant_id: int,
        is_lead_tenant: bool = False,
        rent_share: Decimal | None = None,
    ) -> None:
        self._lease_tenant_id = lease_tenant_id
        self._lease_id = lease_id
        self._tenant_id = tenant_id
        self._is_lead_tenant = is_lead_tenant
        self._rent_share = rent_share

    def set_as_lead_tenant(self) -> None:
        self._is_lead_tenant = True

    def clear_lead_tenant(self) -> None:
        self._is_lead_tenant = False

    def update_rent_share(self, rent_share: Decimal | None) -> None:
        if rent_share is not None and rent_share < 0:
            raise ValueError("Rent share cannot be negative.")
        self._rent_share = rent_share

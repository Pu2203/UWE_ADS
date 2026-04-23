"""Author: Quang - 25037726"""

from __future__ import annotations

from decimal import Decimal


class Apartment:
    def __init__(
        self,
        apartment_id: int,
        apartment_num: str,
        property_type: str,
        bedrooms: int,
        bathrooms: int,
        floor: int | None,
        furnishing_type: str | None,
        parking_type: str | None,
        council_tax_band: str | None,
        square_feet: Decimal | None,
        max_tenant: int,
        occupancy_status: str,
        price: Decimal,
        description: str | None,
    ) -> None:
        self._apartment_id = apartment_id
        self._apartment_num = apartment_num
        self._property_type = property_type
        self._bedrooms = bedrooms
        self._bathrooms = bathrooms
        self._floor = floor
        self._furnishing_type = furnishing_type
        self._parking_type = parking_type
        self._council_tax_band = council_tax_band
        self._square_feet = square_feet
        self._max_tenant = max_tenant
        self._occupancy_status = occupancy_status
        self._price = price
        self._description = description

    @property
    def apartment_id(self) -> int:
        return self._apartment_id

    @apartment_id.setter
    def apartment_id(self, value: int) -> None:
        self._apartment_id = value

    @property
    def apartment_num(self) -> str:
        return self._apartment_num

    @apartment_num.setter
    def apartment_num(self, value: str) -> None:
        self._apartment_num = value

    @property
    def property_type(self) -> str:
        return self._property_type

    @property_type.setter
    def property_type(self, value: str) -> None:
        self._property_type = value

    @property
    def bedrooms(self) -> int:
        return self._bedrooms

    @bedrooms.setter
    def bedrooms(self, value: int) -> None:
        self._bedrooms = value

    @property
    def bathrooms(self) -> int:
        return self._bathrooms

    @bathrooms.setter
    def bathrooms(self, value: int) -> None:
        self._bathrooms = value

    @property
    def floor(self) -> int | None:
        return self._floor

    @floor.setter
    def floor(self, value: int | None) -> None:
        self._floor = value

    @property
    def furnishing_type(self) -> str | None:
        return self._furnishing_type

    @furnishing_type.setter
    def furnishing_type(self, value: str | None) -> None:
        self._furnishing_type = value

    @property
    def parking_type(self) -> str | None:
        return self._parking_type

    @parking_type.setter
    def parking_type(self, value: str | None) -> None:
        self._parking_type = value

    @property
    def council_tax_band(self) -> str | None:
        return self._council_tax_band

    @council_tax_band.setter
    def council_tax_band(self, value: str | None) -> None:
        self._council_tax_band = value

    @property
    def square_feet(self) -> Decimal | None:
        return self._square_feet

    @square_feet.setter
    def square_feet(self, value: Decimal | None) -> None:
        self._square_feet = value

    @property
    def max_tenant(self) -> int:
        return self._max_tenant

    @max_tenant.setter
    def max_tenant(self, value: int) -> None:
        self._max_tenant = value

    @property
    def occupancy_status(self) -> str:
        return self._occupancy_status

    @occupancy_status.setter
    def occupancy_status(self, value: str) -> None:
        self._occupancy_status = value

    @property
    def price(self) -> Decimal:
        return self._price

    @price.setter
    def price(self, value: Decimal) -> None:
        self._price = value

    @property
    def description(self) -> str | None:
        return self._description

    @description.setter
    def description(self, value: str | None) -> None:
        self._description = value

    def mark_maintenance(self) -> None:
        self.occupancy_status = "MAINTENANCE"

    def mark_vacant(self) -> None:
        self.occupancy_status = "AVAILABLE"

    def update_property_details(
        self,
        *,
        apartment_num: str | None = None,
        property_type: str | None = None,
        bedrooms: int | None = None,
        bathrooms: int | None = None,
        floor: int | None = None,
        furnishing_type: str | None = None,
        parking_type: str | None = None,
        council_tax_band: str | None = None,
        square_feet: Decimal | None = None,
        max_tenant: int | None = None,
        occupancy_status: str | None = None,
        price: Decimal | None = None,
        description: str | None = None,
    ) -> None:
        if apartment_num is not None:
            self.apartment_num = apartment_num
        if property_type is not None:
            self.property_type = property_type
        if bedrooms is not None:
            self.bedrooms = bedrooms
        if bathrooms is not None:
            self.bathrooms = bathrooms
        if floor is not None:
            self.floor = floor
        if furnishing_type is not None:
            self.furnishing_type = furnishing_type
        if parking_type is not None:
            self.parking_type = parking_type
        if council_tax_band is not None:
            self.council_tax_band = council_tax_band
        if square_feet is not None:
            self.square_feet = square_feet
        if max_tenant is not None:
            self.max_tenant = max_tenant
        if occupancy_status is not None:
            self.occupancy_status = occupancy_status
        if price is not None:
            self.price = price
        if description is not None:
            self.description = description

    def is_available(self) -> bool:
        return self.occupancy_status == "AVAILABLE"

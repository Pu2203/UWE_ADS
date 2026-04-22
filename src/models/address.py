from __future__ import annotations



class Address:
    def __init__(
        self,
        address_id: int,
        building_name: str,
        street: str,
        city: str,
        postcode: str,
        country: str,
    ) -> None:
        self._address_id = address_id
        self._building_name = building_name
        self._street = street
        self._city = city
        self._postcode = postcode
        self._country = country

    def get_full_address(self) -> str:
        return f"{self._building_name}, {self._street}, {self._city}, {self._postcode}, {self._country}"

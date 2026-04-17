from __future__ import annotations

from enum import Enum


class ApartmentStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    OCCUPIED = "OCCUPIED"
    MAINTENANCE = "MAINTENANCE"
    INACTIVE = "INACTIVE"

    @property
    def label(self) -> str:
        return {
            "AVAILABLE": "Available",
            "OCCUPIED": "Occupied",
            "MAINTENANCE": "Under Maintenance",
            "INACTIVE": "Inactive",
        }[self.value]


class ApartmentType(str, Enum):
    STUDIO = "STUDIO"
    ONE_BED = "ONE_BED"
    TWO_BED = "TWO_BED"
    THREE_BED = "THREE_BED"
    PENTHOUSE = "PENTHOUSE"

    @property
    def label(self) -> str:
        return {
            "STUDIO": "Studio",
            "ONE_BED": "1 Bedroom",
            "TWO_BED": "2 Bedrooms",
            "THREE_BED": "3 Bedrooms",
            "PENTHOUSE": "Penthouse",
        }[self.value]

from __future__ import annotations
from dataclasses import dataclass
from typing import List

from shapely.geometry import Polygon

from beld.models import Room

@dataclass
class ParkingSpec:
    slots: int = 1
    slot_width_m: float = 2.5
    slot_length_m: float = 5.0
    reserve_front_yard: bool = True


def add_parking_zone(envelope: Polygon, rooms: List[Room], slots: int = 1, orientation: str = "horizontal") -> List[Room]:
    if slots <= 0:
        return rooms
    minx, miny, maxx, maxy = envelope.bounds
    w = maxx - minx
    h = maxy - miny
    if orientation == "vertical":
        depth = min(max(5.0, h * 0.12), h * 0.2)
        poly = Polygon([(minx, maxy - depth), (maxx, maxy - depth), (maxx, maxy), (minx, maxy)])
    else:
        width = min(max(5.0, w * 0.18), w * 0.3)
        poly = Polygon([(minx, miny), (minx + width, miny), (minx + width, maxy), (minx, maxy)])
    rooms.append(Room(f"Parking_{slots}", poly, "parking", float(poly.area)))
    return rooms

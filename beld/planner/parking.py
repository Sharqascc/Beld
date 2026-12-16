from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional, Tuple

from shapely.geometry import Polygon

from beld.models import Room


@dataclass
class ParkingSpec:
    slots: int = 1
    slot_width_m: float = 2.5
    slot_length_m: float = 5.0
    reserve_front_yard: bool = True


def reserve_parking(envelope: Polygon, slots: int = 1,
                    road_side: str = "north") -> Tuple[Optional[Room], Polygon]:
    """Reserve a parking bay at the road edge.

    Only the bay column is removed from the usable envelope, so the
    remaining frontage stays available for rooms.
    """
    if slots <= 0:
        return None, envelope

    spec = ParkingSpec(slots=slots)
    minx, miny, maxx, maxy = envelope.bounds
    W, H = maxx - minx, maxy - miny

    if road_side not in ("north", "south", "east", "west"):
        return None, envelope

    if road_side in ("north", "south"):
        bay_w = min(slots * spec.slot_width_m, W)
        bay_d = spec.slot_length_m
        if H <= bay_d + 4.0 or W <= bay_w + 6.0:
            return None, envelope
        if road_side == "north":
            park = Polygon([(minx, maxy - bay_d), (minx + bay_w, maxy - bay_d),
                            (minx + bay_w, maxy), (minx, maxy)])
        else:
            park = Polygon([(minx, miny), (minx + bay_w, miny),
                            (minx + bay_w, miny + bay_d), (minx, miny + bay_d)])
        # rooms occupy the column to the right of the parking bay
        usable = Polygon([(minx + bay_w, miny), (maxx, miny),
                          (maxx, maxy), (minx + bay_w, maxy)])
    else:
        bay_d = spec.slot_length_m
        bay_w = min(slots * spec.slot_width_m, H)
        if W <= bay_d + 6.0 or H <= bay_w + 4.0:
            return None, envelope
        if road_side == "west":
            park = Polygon([(minx, miny), (minx + bay_d, miny),
                            (minx + bay_d, miny + bay_w), (minx, miny + bay_w)])
            usable = Polygon([(minx + bay_d, miny), (maxx, miny),
                              (maxx, maxy), (minx + bay_d, maxy)])
        else:
            park = Polygon([(maxx - bay_d, miny), (maxx, miny),
                            (maxx, miny + bay_w), (maxx - bay_d, miny + bay_w)])
            usable = Polygon([(minx, miny), (maxx - bay_d, miny),
                              (maxx - bay_d, maxy), (minx, maxy)])

    if park.is_empty or park.area <= 0 or usable.is_empty or usable.area <= 0:
        return None, envelope

    return Room(f"Parking_{slots}", park, "parking", float(park.area)), usable

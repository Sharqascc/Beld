from __future__ import annotations
from typing import List

from shapely.geometry import Polygon

from beld.models import Room
from beld.brief.schema import LayoutBrief
from beld.rules.schema import RuleProfile
from .adjacency import build_adjacency_targets
from .parking import reserve_parking
from .placement import place_rooms


def allocate_rooms(envelope: Polygon, brief: LayoutBrief, rules: RuleProfile,
                   orientation: str = "horizontal",
                   use_adjacency: bool = True) -> List[Room]:
    parking: List[Room] = []
    usable = envelope

    want_parking = (
        getattr(rules.plot, "parking_required", False)
        or getattr(brief.preferences, "parking_slots", 0) > 0
    )
    if want_parking:
        slots = getattr(brief.preferences, "parking_slots", 0) or 1
        road_side = getattr(brief.site, "road_side", None) or "north"
        park_room, usable = reserve_parking(envelope, slots=slots,
                                            road_side=road_side)
        if park_room is not None:
            parking.append(park_room)

    targets = build_adjacency_targets(brief, rules) if use_adjacency else None
    rooms = place_rooms(usable, brief, rules, orientation=orientation,
                        adjacency_targets=targets)
    return rooms + parking

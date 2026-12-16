from __future__ import annotations
from typing import List, Optional

from shapely.geometry import Polygon

from beld.models import Room
from beld.brief.schema import LayoutBrief
from beld.rules.schema import RuleProfile
from .adjacency import build_adjacency_targets
from .parking import reserve_parking
from .placement import place_rooms


def allocate_rooms(envelope: Polygon, brief: LayoutBrief, rules: RuleProfile,
                   orientation: str = "horizontal",
                   ordering: str = "adjacency",
                   force_rows: Optional[int] = None,
                   use_adjacency: Optional[bool] = None) -> List[Room]:
    if use_adjacency is not None:
        ordering = "adjacency" if use_adjacency else "brief"

    parking: List[Room] = []
    usable = envelope
    want_parking = (
        getattr(rules.plot, "parking_required", False)
        or getattr(brief.preferences, "parking_slots", 0) > 0
    )
    if want_parking:
        slots = getattr(brief.preferences, "parking_slots", 0) or 1
        road = getattr(brief.site, "road_side", None) or "north"
        park, usable = reserve_parking(envelope, slots=slots, road_side=road)
        if park is not None:
            parking.append(park)

    targets = build_adjacency_targets(brief, rules) if ordering == "adjacency" else None
    rooms = place_rooms(usable, brief, rules, orientation=orientation,
                        adjacency_targets=targets, ordering=ordering,
                        force_rows=force_rows)
    return rooms + parking

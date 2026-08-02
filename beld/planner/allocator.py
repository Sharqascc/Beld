from __future__ import annotations
from typing import List
from shapely.geometry import Polygon

from beld.models import Room
from beld.brief.schema import LayoutBrief
from beld.rules.schema import RuleProfile
from .entry import place_with_entry_bias
from .parking import add_parking_zone

def allocate_rooms(envelope: Polygon, brief: LayoutBrief, rules: RuleProfile, orientation: str = "horizontal") -> List[Room]:
    rooms = place_with_entry_bias(envelope, brief, rules, orientation=orientation)
    if rules.plot.parking_required or brief.preferences.parking_slots > 0:
        slots = brief.preferences.parking_slots or 1
        rooms = add_parking_zone(envelope, rooms, slots=slots, orientation=orientation)
    return rooms

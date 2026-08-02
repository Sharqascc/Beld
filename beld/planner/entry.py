from __future__ import annotations
from typing import Dict, List, Tuple
from shapely.geometry import Polygon

from beld.models import Room
from beld.brief.schema import LayoutBrief
from beld.rules.schema import RuleProfile
from .boundary import build_boundary_zones


def place_with_entry_bias(envelope: Polygon, brief: LayoutBrief, rules: RuleProfile, orientation: str = "horizontal") -> List[Room]:
    minx, miny, maxx, maxy = envelope.bounds
    counts = {r.type: r.count for r in brief.rooms}
    zones = build_boundary_zones(envelope, road_side=brief.site.road_side or "north")

    sequence: List[str] = []
    if counts.get("living", 0):
        sequence.extend(["living"] * counts.get("living", 0))
    if counts.get("kitchen", 0):
        sequence.extend(["kitchen"] * counts.get("kitchen", 0))
    if counts.get("bedroom", 0):
        sequence.extend(["bedroom"] * counts.get("bedroom", 0))
    if counts.get("bathroom", 0):
        sequence.extend(["bathroom"] * counts.get("bathroom", 0))
    if not sequence:
        sequence = ["living", "kitchen", "bedroom", "bedroom", "bathroom"]

    rooms: List[Room] = []
    n = len(sequence)
    if orientation == "vertical":
        step = (maxy - miny) / n
        for i, room_type in enumerate(sequence):
            if room_type == "living":
                y1 = maxy - (i + 1) * step
                y2 = maxy - i * step
            elif room_type == "kitchen":
                y1 = maxy - (i + 1) * step
                y2 = maxy - i * step
            else:
                y1 = miny + i * step
                y2 = miny + (i + 1) * step
            poly = Polygon([(minx, y1), (maxx, y1), (maxx, y2), (minx, y2)])
            rooms.append(Room(f"{room_type.title()}_{i+1}", poly, room_type, float(poly.area)))
    else:
        step = (maxx - minx) / n
        for i, room_type in enumerate(sequence):
            if room_type == "living":
                x1 = minx + i * step
                x2 = minx + (i + 1) * step
            elif room_type == "kitchen":
                x1 = minx + i * step
                x2 = minx + (i + 1) * step
            else:
                x1 = maxx - (i + 1) * step
                x2 = maxx - i * step
            poly = Polygon([(x1, miny), (x2, miny), (x2, maxy), (x1, maxy)])
            rooms.append(Room(f"{room_type.title()}_{i+1}", poly, room_type, float(poly.area)))
    return rooms

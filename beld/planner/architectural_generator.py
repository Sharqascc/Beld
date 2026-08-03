
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Tuple
from shapely.geometry import box, Polygon

from beld.brief.schema import LayoutBrief
from beld.rules.schema import RuleProfile
from beld.models import Room
from dataclasses import dataclass
from shapely.geometry import LineString
from .compute_envelope import compute_buildable_envelope
from .parking import add_parking_zone
from .compliance import check_compliance

ZONE_PUBLIC = "public"
ZONE_TRANSITION = "transition"
ZONE_PRIVATE = "private"
ZONE_SERVICE = "service"

ROOM_ZONE = {
    "living": ZONE_PUBLIC,
    "entry": ZONE_PUBLIC,
    "foyer": ZONE_PUBLIC,
    "parking": ZONE_PUBLIC,
    "dining": ZONE_TRANSITION,
    "family": ZONE_TRANSITION,
    "kitchen": ZONE_SERVICE,
    "utility": ZONE_SERVICE,
    "store": ZONE_SERVICE,
    "bedroom": ZONE_PRIVATE,
    "bathroom": ZONE_PRIVATE,
}

ADJ_WEIGHTS = {
    ("living", "kitchen"): 5,
    ("living", "dining"): 5,
    ("kitchen", "utility"): 5,
    ("bedroom", "bathroom"): 5,
    ("living", "bedroom"): -5,
    ("kitchen", "bedroom"): -5,
    ("bathroom", "living"): -5,
}

def _adj_weights_json_safe():
    return [{"from": a, "to": b, "weight": w} for (a, b), w in ADJ_WEIGHTS.items()]

@dataclass
class SimpleWall:
    wall_id: str
    line: object
    is_exterior: bool = True
    length: float = 0.0

    @property
    def x1(self):
        return float(self.line.coords[0][0])

    @property
    def y1(self):
        return float(self.line.coords[0][1])

    @property
    def x2(self):
        return float(self.line.coords[-1][0])

    @property
    def y2(self):
        return float(self.line.coords[-1][1])

    @property
    def coords(self):
        return [(self.x1, self.y1), (self.x2, self.y2)]

@dataclass
class LayoutResult:
    rooms: List[Room]
    metadata: Dict[str, object]
    doors: List[object]
    windows: List[object]
    walls: List[object]


def _site_poly(brief: LayoutBrief) -> Polygon:
    if brief.site.plot_boundary:
        return Polygon(brief.site.plot_boundary)
    side = (brief.site.plot_area_m2 or 500.0) ** 0.5
    return box(0, 0, side, side)


def _room_count_dict(brief: LayoutBrief) -> Dict[str, int]:
    out = {}
    for r in brief.rooms:
        out[r.type] = out.get(r.type, 0) + r.count
    return out


def _make_rect(minx, miny, maxx, maxy, label, room_type):
    poly = box(minx, miny, maxx, maxy)
    return Room(label, poly, room_type, float(poly.area))


def _plan_by_bands(envelope: Polygon, brief: LayoutBrief, rules: RuleProfile):
    minx, miny, maxx, maxy = envelope.bounds
    w = maxx - minx
    h = maxy - miny
    front_h = h * 0.28
    mid_h = h * 0.32
    rear_h = h - front_h - mid_h
    y0 = miny
    y1 = y0 + front_h
    y2 = y1 + mid_h

    rooms = []
    parking_slots = max(1, brief.preferences.parking_slots or 0)
    if rules.plot.parking_required or parking_slots > 0:
        rooms = add_parking_zone(envelope, rooms, slots=parking_slots, orientation="horizontal")

    rooms.append(_make_rect(minx, y0, maxx * 0.62, y1, "Living", "living"))
    rooms.append(_make_rect(maxx * 0.62, y0, maxx, y1, "Entry", "entry"))
    rooms.append(_make_rect(minx, y1, maxx * 0.5, y2, "Kitchen", "kitchen"))
    rooms.append(_make_rect(maxx * 0.5, y1, maxx, y2, "Dining", "dining"))
    rooms.append(_make_rect(minx, y2, minx + w * 0.5, maxy, "Bedroom_1", "bedroom"))
    rooms.append(_make_rect(minx + w * 0.5, y2, maxx, maxy, "Bedroom_2", "bedroom"))
    rooms.append(_make_rect(maxx * 0.72, y2, maxx, maxy, "Bathroom", "bathroom"))
    return rooms



def _make_simple_doors(rooms: List[Room]):
    doors = []
    for i, r in enumerate(rooms):
        if r.room_type == "living":
            doors.append(SimpleDoor(
                door_id=f"{r.id}_entry_door",
                wall_id=f"wall_{i}_1",
                room_a=r.id,
                room_b="outside",
            ))
        elif r.room_type == "kitchen":
            doors.append(SimpleDoor(
                door_id=f"{r.id}_dining_door",
                wall_id=f"wall_{i}_2",
                room_a=r.id,
                room_b="dining",
            ))
        elif r.room_type == "bedroom":
            doors.append(SimpleDoor(
                door_id=f"{r.id}_bathroom_door",
                wall_id=f"wall_{i}_3",
                room_a=r.id,
                room_b="bathroom",
            ))
    return doors


def _make_simple_walls(rooms: List[Room]):
    walls = []
    for i, r in enumerate(rooms):
        walls.append(SimpleWall(f"wall_{i}_1", line=r.polygon.boundary, is_exterior=True, length=float(r.polygon.boundary.length)))
    return walls


def score_architectural_layout(rooms: List[Room]) -> float:
    score = 0.0
    order = [r.room_type for r in rooms]
    for (a, b), w in ADJ_WEIGHTS.items():
        if a in order and b in order:
            score += w
    if order and order[0] == "parking":
        score += 4
    if any(r.room_type == "kitchen" for r in rooms) and any(r.room_type == "dining" for r in rooms):
        score += 5
    if any(r.room_type == "bedroom" for r in rooms) and any(r.room_type == "bathroom" for r in rooms):
        score += 5
    return score


def generate_architectural_layout(brief: LayoutBrief, rules: RuleProfile):
    site = _site_poly(brief)
    envelope = compute_buildable_envelope(site.exterior.coords if hasattr(site, 'exterior') else list(site.boundary.coords), {
        'front': rules.plot.front_setback_m,
        'rear': rules.plot.rear_setback_m,
        'side': rules.plot.side_setback_m,
    })
    if envelope.is_empty:
        envelope = site
    rooms = _plan_by_bands(envelope, brief, rules)
    doors = _make_simple_doors(rooms)
    walls = _make_simple_walls(rooms)
    dummy = type('P', (), {'rooms': rooms, 'doors': doors, 'windows': [], 'walls': walls, 'metadata': {}})()
    metadata = {
        'layout_name': 'architectural-zoned-bands',
        'architectural_score': score_architectural_layout(rooms),
        'compliance': check_compliance(dummy, rules).__dict__,
        'zone_model': ROOM_ZONE,
        'adjacency_weights': _adj_weights_json_safe(),
    }
    return LayoutResult(rooms=rooms, metadata=metadata, doors=doors, windows=[], walls=walls)

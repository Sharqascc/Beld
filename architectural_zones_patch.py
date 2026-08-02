
from dataclasses import dataclass
from typing import Dict, List, Tuple
from shapely.geometry import Polygon, box

ZONE_PUBLIC = "public"
ZONE_TRANSITION = "transition"
ZONE_PRIVATE = "private"
ZONE_SERVICE = "service"

@dataclass
class ZoneBlock:
    name: str
    polygon: Polygon


def _site_poly(brief):
    if brief.site.plot_boundary:
        return Polygon(brief.site.plot_boundary)
    side = (brief.site.plot_area_m2 or 500.0) ** 0.5
    return box(0, 0, side, side)


def build_zone_blocks(brief, rules):
    site = _site_poly(brief)
    minx, miny, maxx, maxy = site.bounds
    w = maxx - minx
    h = maxy - miny
    front = max(h * 0.28, 6.0)
    middle = max(h * 0.24, 5.0)
    rear = h - front - middle
    if rear < h * 0.2:
        rear = h * 0.2
        middle = h - front - rear
    y0 = miny
    public = box(minx, y0, maxx, y0 + front)
    transition = box(minx, y0 + front, maxx, y0 + front + middle)
    private = box(minx, y0 + front + middle, maxx, maxy)
    service = box(minx + w * 0.68, y0 + front, maxx, y0 + front + middle)
    return {
        ZONE_PUBLIC: ZoneBlock(ZONE_PUBLIC, public),
        ZONE_TRANSITION: ZoneBlock(ZONE_TRANSITION, transition),
        ZONE_PRIVATE: ZoneBlock(ZONE_PRIVATE, private),
        ZONE_SERVICE: ZoneBlock(ZONE_SERVICE, service),
    }


def room_zone_map():
    return {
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


def assign_rooms_to_zones(brief, rooms):
    mapping = room_zone_map()
    out = []
    for r in rooms:
        out.append((r, mapping.get(r.type if hasattr(r, 'type') else r.room_type, ZONE_PRIVATE)))
    return out


def adjacency_matrix(brief):
    return {
        ("living", "dining"): 5,
        ("living", "kitchen"): 4,
        ("kitchen", "utility"): 5,
        ("bedroom", "bathroom"): 5,
        ("living", "bedroom"): -4,
        ("kitchen", "bedroom"): -5,
        ("toilet", "kitchen"): -10,
    }

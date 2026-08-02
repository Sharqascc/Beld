from __future__ import annotations
from dataclasses import dataclass
from typing import List
from shapely.geometry import Polygon

from beld.models import Room

@dataclass
class LayoutCandidate:
    rooms: List[Room]
    score: float = 0.0
    layout_name: str = ""
    notes: str = ""

def make_horizontal_candidate(envelope: Polygon, counts: dict) -> List[Room]:
    minx, miny, maxx, maxy = envelope.bounds
    width = maxx - minx
    total = max(1, sum(counts.values()))
    slice_w = width / total
    rooms = []
    idx = 0
    for room_type, count in counts.items():
        for i in range(count):
            x1 = minx + idx * slice_w
            x2 = x1 + slice_w
            poly = Polygon([(x1, miny), (x2, miny), (x2, maxy), (x1, maxy)])
            rooms.append(Room(f"{room_type.title()}_{i+1}", poly, room_type, float(poly.area)))
            idx += 1
    return rooms

def make_vertical_candidate(envelope: Polygon, counts: dict) -> List[Room]:
    minx, miny, maxx, maxy = envelope.bounds
    height = maxy - miny
    total = max(1, sum(counts.values()))
    slice_h = height / total
    rooms = []
    idx = 0
    for room_type, count in counts.items():
        for i in range(count):
            y1 = miny + idx * slice_h
            y2 = y1 + slice_h
            poly = Polygon([(minx, y1), (maxx, y1), (maxx, y2), (minx, y2)])
            rooms.append(Room(f"{room_type.title()}_{i+1}", poly, room_type, float(poly.area)))
            idx += 1
    return rooms

from __future__ import annotations
from typing import Dict, List, Tuple
from shapely.geometry import Polygon

from beld.models import Room
from .graph import graph_order

def place_rooms_from_graph(envelope: Polygon, room_counts: Dict[str, int], adjacency_targets: List[Tuple[str, str]], orientation: str = "horizontal") -> List[Room]:
    minx, miny, maxx, maxy = envelope.bounds
    w = maxx - minx
    h = maxy - miny
    order = graph_order(room_counts, adjacency_targets)
    sequence: List[str] = []
    for rt in order:
        sequence.extend([rt] * room_counts.get(rt, 0))
    if not sequence:
        sequence = ["living", "kitchen", "bedroom", "bedroom", "bathroom"]
    rooms: List[Room] = []
    n = len(sequence)
    if orientation == "vertical":
        step = h / n
        for i, room_type in enumerate(sequence):
            y1 = miny + i * step
            y2 = miny + (i + 1) * step
            poly = Polygon([(minx, y1), (maxx, y1), (maxx, y2), (minx, y2)])
            rooms.append(Room(f"{room_type.title()}_{i+1}", poly, room_type, float(poly.area)))
    else:
        step = w / n
        for i, room_type in enumerate(sequence):
            x1 = minx + i * step
            x2 = minx + (i + 1) * step
            poly = Polygon([(x1, miny), (x2, miny), (x2, maxy), (x1, maxy)])
            rooms.append(Room(f"{room_type.title()}_{i+1}", poly, room_type, float(poly.area)))
    return rooms

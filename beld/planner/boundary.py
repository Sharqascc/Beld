from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple
from shapely.geometry import Polygon

@dataclass
class BoundaryZones:
    front: Polygon
    rear: Polygon
    left: Polygon
    right: Polygon
    core: Polygon


def _split_by_axis(poly: Polygon, ratio: float = 0.2, axis: str = "x", from_start: bool = True) -> Polygon:
    minx, miny, maxx, maxy = poly.bounds
    if axis == "x":
        dx = (maxx - minx) * ratio
        if from_start:
            return Polygon([(minx, miny), (minx + dx, miny), (minx + dx, maxy), (minx, maxy)])
        return Polygon([(maxx - dx, miny), (maxx, miny), (maxx, maxy), (maxx - dx, maxy)])
    else:
        dy = (maxy - miny) * ratio
        if from_start:
            return Polygon([(minx, miny), (maxx, miny), (maxx, miny + dy), (minx, miny + dy)])
        return Polygon([(minx, maxy - dy), (maxx, maxy - dy), (maxx, maxy), (minx, maxy)])


def build_boundary_zones(envelope: Polygon, road_side: str = "north") -> BoundaryZones:
    road = (road_side or "north").lower()
    if road in {"north", "top"}:
        front = _split_by_axis(envelope, 0.22, axis="y", from_start=False)
        rear = _split_by_axis(envelope, 0.18, axis="y", from_start=True)
        left = _split_by_axis(envelope, 0.12, axis="x", from_start=True)
        right = _split_by_axis(envelope, 0.12, axis="x", from_start=False)
    elif road in {"south", "bottom"}:
        front = _split_by_axis(envelope, 0.22, axis="y", from_start=True)
        rear = _split_by_axis(envelope, 0.18, axis="y", from_start=False)
        left = _split_by_axis(envelope, 0.12, axis="x", from_start=True)
        right = _split_by_axis(envelope, 0.12, axis="x", from_start=False)
    elif road in {"east", "right"}:
        front = _split_by_axis(envelope, 0.22, axis="x", from_start=False)
        rear = _split_by_axis(envelope, 0.18, axis="x", from_start=True)
        left = _split_by_axis(envelope, 0.12, axis="y", from_start=True)
        right = _split_by_axis(envelope, 0.12, axis="y", from_start=False)
    else:
        front = _split_by_axis(envelope, 0.22, axis="x", from_start=True)
        rear = _split_by_axis(envelope, 0.18, axis="x", from_start=False)
        left = _split_by_axis(envelope, 0.12, axis="y", from_start=True)
        right = _split_by_axis(envelope, 0.12, axis="y", from_start=False)

    core = envelope
    return BoundaryZones(front=front, rear=rear, left=left, right=right, core=core)

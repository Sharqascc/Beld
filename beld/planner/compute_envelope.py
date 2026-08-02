from __future__ import annotations
from shapely.geometry import Polygon

def compute_buildable_envelope(boundary, setbacks):
    poly = Polygon(boundary)
    front = float(setbacks.get("front", 0.0))
    rear = float(setbacks.get("rear", 0.0))
    side = float(setbacks.get("side", 0.0))
    minx, miny, maxx, maxy = poly.bounds
    inner = Polygon([
        (minx + side, miny + rear),
        (maxx - side, miny + rear),
        (maxx - side, maxy - front),
        (minx + side, maxy - front),
    ])
    return inner if inner.is_valid and not inner.is_empty else Polygon()

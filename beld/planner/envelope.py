from __future__ import annotations
from typing import List, Tuple
from shapely.geometry import Polygon

def compute_buildable_envelope(boundary: List[Tuple[float, float]], setbacks: dict) -> Polygon:
    poly = Polygon(boundary)
    setback = float(max(setbacks.get("front", 0), setbacks.get("rear", 0), setbacks.get("side", 0)))
    if setback <= 0:
        return poly
    inset = poly.buffer(-setback)
    if inset.is_empty:
        return poly
    if inset.geom_type == "MultiPolygon":
        inset = max(inset.geoms, key=lambda g: g.area)
    return inset

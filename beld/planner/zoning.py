from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List

from beld.brief.schema import LayoutBrief

@dataclass
class Zone:
    name: str
    ratio: float
    rooms: List[str]

DEFAULT_ZONES = [
    Zone("public", 0.30, ["living", "dining"]),
    Zone("service", 0.20, ["kitchen", "bathroom", "utility"]),
    Zone("private", 0.35, ["bedroom"]),
    Zone("circulation", 0.15, ["hallway", "stair"]),
]

def assign_zones(brief: LayoutBrief) -> Dict[str, float]:
    counts = {r.type: r.count for r in brief.rooms}
    zones = {z.name: z.ratio for z in DEFAULT_ZONES}
    if brief.preferences.open_kitchen:
        zones["public"] += 0.05
        zones["service"] -= 0.05
    if counts.get("bedroom", 0) >= 3:
        zones["private"] += 0.05
        zones["public"] -= 0.05
    return zones

def zone_order(brief: LayoutBrief) -> List[str]:
    counts = {r.type: r.count for r in brief.rooms}
    order = ["public", "service", "private", "circulation"]
    if counts.get("bedroom", 0) >= 3:
        order = ["public", "private", "service", "circulation"]
    return order

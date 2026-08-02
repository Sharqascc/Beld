from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict

@dataclass
class RoomRule:
    min_area_m2: float
    min_width_m: float = 0.0
    min_length_m: float = 0.0

@dataclass
class PlotRules:
    front_setback_m: float
    rear_setback_m: float
    side_setback_m: float
    far: float
    coverage: float
    max_height_m: float
    min_corridor_width_m: float = 1.0
    parking_required: bool = True
    room_rules: Dict[str, RoomRule] = field(default_factory=dict)

@dataclass
class RuleProfile:
    jurisdiction: str
    building_type: str
    plot: PlotRules

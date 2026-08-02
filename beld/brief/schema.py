from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Tuple

@dataclass
class RoomRequest:
    type: str
    count: int = 1
    min_area_m2: Optional[float] = None
    preferred_area_m2: Optional[float] = None

@dataclass
class Preferences:
    open_kitchen: bool = False
    natural_light: bool = True
    vastu: bool = False
    parking_slots: int = 0
    style: str = "modern"

@dataclass
class SiteConstraints:
    plot_area_m2: float
    plot_boundary: Optional[List[Tuple[float, float]]] = None
    road_side: Optional[str] = None
    city: Optional[str] = None
    authority: Optional[str] = None
    building_type: str = "house"
    floors: int = 1

@dataclass
class LayoutBrief:
    site: SiteConstraints
    rooms: List[RoomRequest] = field(default_factory=list)
    preferences: Preferences = field(default_factory=Preferences)
    notes: str = ""
    raw_prompt: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

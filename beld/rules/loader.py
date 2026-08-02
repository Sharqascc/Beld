from __future__ import annotations
from pathlib import Path
import json
try:
    import yaml
except Exception:
    yaml = None

from .schema import RuleProfile, PlotRules, RoomRule
from .india import GENERIC_RESIDENTIAL_RULES, VADODARA_RULES

_PRESETS = {
    "generic": GENERIC_RESIDENTIAL_RULES,
    "vadodara": VADODARA_RULES,
}

def _to_profile(data: dict, jurisdiction: str) -> RuleProfile:
    plot = data.get("plot", data)
    room_rules = {}
    for k, v in (plot.get("room_rules") or {}).items():
        room_rules[k] = RoomRule(**v) if isinstance(v, dict) else RoomRule(float(v))
    return RuleProfile(
        jurisdiction=data.get("jurisdiction", jurisdiction),
        building_type=data.get("building_type", "residential_house"),
        plot=PlotRules(
            front_setback_m=float(plot.get("front_setback_m", 3.0)),
            rear_setback_m=float(plot.get("rear_setback_m", 3.0)),
            side_setback_m=float(plot.get("side_setback_m", 1.5)),
            far=float(plot.get("far", 1.5)),
            coverage=float(plot.get("coverage", 0.55)),
            max_height_m=float(plot.get("max_height_m", 10.5)),
            min_corridor_width_m=float(plot.get("min_corridor_width_m", 1.0)),
            parking_required=bool(plot.get("parking_required", True)),
            room_rules=room_rules,
        ),
    )

def load_rules(path: str | None = None, jurisdiction: str = "generic") -> RuleProfile:
    if path:
        p = Path(path)
        if p.exists():
            if p.suffix.lower() in {".yaml", ".yml"} and yaml is not None:
                data = yaml.safe_load(p.read_text())
            else:
                data = json.loads(p.read_text())
            return _to_profile(data, jurisdiction)
    return _to_profile(_PRESETS.get(jurisdiction.lower(), GENERIC_RESIDENTIAL_RULES), jurisdiction)

from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List

from beld.brief.schema import LayoutBrief
from beld.rules.schema import RuleProfile

@dataclass
class LayoutConstraintReport:
    errors: List[str]
    warnings: List[str]


def check_basic_constraints(brief: LayoutBrief, rules: RuleProfile) -> LayoutConstraintReport:
    errors: List[str] = []
    warnings: List[str] = []
    counts = {r.type: r.count for r in brief.rooms}
    rr = rules.plot.room_rules

    for room_type, rule in rr.items():
        if counts.get(room_type, 0) and rule.min_area_m2 <= 0:
            warnings.append(f"Rule for {room_type} has non-positive min area")

    if brief.site.plot_area_m2 and brief.site.plot_area_m2 < 100:
        warnings.append("Very small plot area; layout may be infeasible")

    if counts.get("bedroom", 0) == 0:
        warnings.append("No bedroom requested")

    if counts.get("living", 0) == 0:
        warnings.append("No living room requested")

    return LayoutConstraintReport(errors=errors, warnings=warnings)

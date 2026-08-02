from __future__ import annotations
from dataclasses import dataclass
from typing import List

from beld.models import FloorPlan
from beld.rules.schema import RuleProfile

@dataclass
class ComplianceReport:
    errors: List[str]
    warnings: List[str]


def check_compliance(plan: FloorPlan, rules: RuleProfile) -> ComplianceReport:
    errors: List[str] = []
    warnings: List[str] = []

    if not plan.rooms:
        errors.append("No rooms in plan")

    total_area = sum(r.area for r in plan.rooms)
    if total_area <= 0:
        errors.append("Non-positive total room area")

    room_rules = rules.plot.room_rules
    room_counts = {}
    for r in plan.rooms:
        room_counts[r.room_type] = room_counts.get(r.room_type, 0) + 1
        if r.room_type == "parking":
            continue
        rr = room_rules.get(r.room_type)
        if rr and r.area < rr.min_area_m2:
            warnings.append(f"Room {r.id} below minimum area for {r.room_type}")

    if rules.plot.parking_required and room_counts.get("parking", 0) == 0:
        errors.append("Parking required by rules but not modeled in this layout")

    if len(plan.doors) < 1:
        errors.append("No doors detected")

    return ComplianceReport(errors=errors, warnings=warnings)

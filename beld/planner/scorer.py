from __future__ import annotations
from typing import List
from shapely.geometry import Polygon

from beld.models import FloorPlan, Room
from beld.brief.schema import LayoutBrief
from beld.rules.schema import RuleProfile
from .compliance import check_compliance

def _aspect_ratio_score(poly: Polygon) -> float:
    minx, miny, maxx, maxy = poly.bounds
    w = maxx - minx
    h = maxy - miny
    if min(w, h) <= 0:
        return 0.0
    r = max(w, h) / min(w, h)
    if r <= 1.5:
        return 1.0
    if r <= 2.5:
        return 0.6
    return 0.2

def score_room_set(rooms: List[Room], brief: LayoutBrief, rules: RuleProfile) -> float:
    counts = {r.type: r.count for r in brief.rooms}
    score = 0.0
    for room in rooms:
        if room.room_type == "parking":
            score += 20
            continue
        rr = rules.plot.room_rules.get(room.room_type)
        if rr and room.area >= rr.min_area_m2:
            score += 15
        else:
            score -= 8
        score += 8 * _aspect_ratio_score(room.polygon)
        if room.room_type == "living" and rooms and rooms[0].room_type == "living":
            score += 3
    for room_type, n in counts.items():
        score += n * 2
    if brief.preferences.open_kitchen:
        score += 4
    if brief.preferences.natural_light:
        score += 3
    return score

def score_plan(plan: FloorPlan, rules: RuleProfile) -> float:
    score = len(plan.rooms) * 10 + len(plan.doors) * 5 + len(plan.windows) * 2
    score -= len(plan.metadata.get("warnings", [])) * 10
    compliance = check_compliance(plan, rules)
    score -= len(compliance.warnings) * 5
    score -= len(compliance.errors) * 20
    return score

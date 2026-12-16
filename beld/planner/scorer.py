from __future__ import annotations
from itertools import combinations
from typing import List

from shapely.geometry import Polygon

from beld.models import FloorPlan, Room
from beld.brief.schema import LayoutBrief
from beld.rules.schema import RuleProfile
from .compliance import check_compliance

_FALLBACK_TARGET = {"living": 20.0, "dining": 12.0, "kitchen": 10.0,
                    "bedroom": 14.0, "bathroom": 5.0, "utility": 4.0}
_PARKING_TARGET = 12.5


def _aspect_ratio_score(poly: Polygon) -> float:
    minx, miny, maxx, maxy = poly.bounds
    w, h = maxx - minx, maxy - miny
    if min(w, h) <= 0:
        return 0.0
    r = max(w, h) / min(w, h)
    if r <= 1.5:
        return 1.0
    if r <= 2.5:
        return 0.6
    return 0.2


def _overlap_area(rooms: List[Room]) -> float:
    total = 0.0
    for a, b in combinations(rooms, 2):
        try:
            if a.polygon.intersects(b.polygon):
                inter = a.polygon.intersection(b.polygon).area
                if inter > 1e-9:
                    total += inter
        except Exception:
            continue
    return total


def _duplicate_count(rooms: List[Room]) -> int:
    return sum(1 for a, b in combinations(rooms, 2)
               if a.polygon.equals(b.polygon))


def _adjacency_hits(rooms: List[Room], targets) -> int:
    if not targets:
        return 0
    seen = set()
    for a, b in zip(rooms, rooms[1:]):
        seen.add(tuple(sorted((a.room_type, b.room_type))))
    return sum(1 for t in targets if tuple(sorted(t)) in seen)


def score_room_set(rooms: List[Room], brief: LayoutBrief,
                   rules: RuleProfile) -> float:
    counts = {r.type: r.count for r in brief.rooms}
    room_rules = getattr(getattr(rules, "plot", None), "room_rules", {}) or {}
    score = 0.0

    for room in rooms:
        if room.room_type == "corridor":
            score += 15.0
            continue
        if room.room_type == "parking":
            target = _PARKING_TARGET
        else:
            rr = room_rules.get(room.room_type)
            target = float(
                getattr(rr, "preferred_area_m2", None)
                or getattr(rr, "min_area_m2", None)
                or _FALLBACK_TARGET.get(room.room_type, 12.0))

        if room.area < 0.9 * target:
            score -= 15.0
        elif room.area > 2.0 * target:
            score -= 10.0 * (room.area / target - 2.0)
        else:
            score += 10.0

        score += 8.0 * _aspect_ratio_score(room.polygon)

    score -= 3.0 * _overlap_area(rooms)
    score -= 40.0 * _duplicate_count(rooms)

    # reward corridor presence
    if any(r.room_type == "corridor" for r in rooms):
        score += 12.0

    # reward satisfied adjacencies
    targets = (brief.extra or {}).get("adjacency_targets")
    if targets:
        score += 6.0 * _adjacency_hits(rooms, targets)

    for room_type, n in counts.items():
        score += n * 2.0
    if brief.preferences.open_kitchen:
        score += 4.0
    if brief.preferences.natural_light:
        score += 3.0
    if rooms and rooms[0].room_type == "living":
        score += 3.0
    if rooms and rooms[-1].room_type == "parking":
        score += 2.0
    return score


def score_plan(plan: FloorPlan, rules: RuleProfile) -> float:
    score = len(plan.rooms) * 10 + len(plan.doors) * 5 + len(plan.windows) * 2
    report = plan.metadata.get("validation_report", {}) or {}
    issues = report.get("issues", []) if isinstance(report, dict) else []
    score -= len(issues) * 10
    design_issues = plan.metadata.get("design_issues", []) or []
    score -= len(design_issues) * 10
    compliance = check_compliance(plan, rules)
    score -= len(compliance.warnings) * 5
    score -= len(compliance.errors) * 20
    return score

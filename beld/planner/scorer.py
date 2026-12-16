from __future__ import annotations
import math
from itertools import combinations
from typing import Dict, List, Optional

from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from beld.models import FloorPlan, Room
from beld.brief.schema import LayoutBrief
from beld.rules.schema import RuleProfile
from .compliance import check_compliance

_FALLBACK_TARGET = {"living": 20.0, "dining": 12.0, "kitchen": 10.0,
                    "bedroom": 14.0, "bathroom": 5.0, "utility": 4.0}
_PARKING_TARGET = 12.5

_WEIGHTS = {
    "geometry": 0.25, "daylight": 0.20, "openness": 0.15,
    "modernity": 0.15, "circulation": 0.15, "adjacency": 0.10,
}
_DAYLIGHT_WEIGHTS = {
    "living":   {"south": 1.5, "east": 0.8, "north": 0.3, "west": 0.3},
    "dining":   {"south": 1.3, "east": 0.9, "north": 0.3, "west": 0.3},
    "bedroom":  {"south": 1.2, "east": 1.0, "north": 0.5, "west": 0.3},
    "kitchen":  {"south": 0.5, "east": 0.8, "north": 0.8, "west": 0.3},
    "bathroom": {"south": 0.4, "east": 0.4, "north": 0.4, "west": 0.4},
    "study":    {"south": 1.0, "east": 1.0, "north": 0.8, "west": 0.3},
}


def _aspect_ratio_score(poly: Polygon) -> float:
    minx, miny, maxx, maxy = poly.bounds
    w, h = maxx - minx, maxy - miny
    if min(w, h) <= 0:
        return 0.0
    r = max(w, h) / min(w, h)
    if r <= 1.5: return 1.0
    if r <= 2.5: return 0.6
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


def _habitable(rooms) -> int:
    return sum(1 for r in rooms if r.room_type not in ("corridor", "parking"))


def _has_corridor(rooms) -> bool:
    return any(r.room_type == "corridor" for r in rooms)


def _exterior_exposures(room: Room, ref) -> Dict[str, float]:
    """Measure exterior wall lengths per compass direction.

    ref can be a Polygon (uses .boundary) or LineString (uses directly).
    Pass unary_union(rooms) so internal walls (room<->room, room<->corridor)
    don't count as exterior, while walls facing any kind of open space do.
    """
    exposures = {"north": 0.0, "south": 0.0, "east": 0.0, "west": 0.0}
    if ref is None:
        return exposures
    try:
        boundary = ref.boundary if getattr(ref, "geom_type", "") == "Polygon" else ref
        cx, cy = room.polygon.centroid.x, room.polygon.centroid.y
        coords = list(room.polygon.exterior.coords)[:-1]
        for i in range(len(coords)):
            x1, y1 = coords[i]
            x2, y2 = coords[(i + 1) % len(coords)]
            length = math.hypot(x2 - x1, y2 - y1)
            if length < 0.05:
                continue
            seg = LineString([(x1, y1), (x2, y2)])
            if seg.intersection(boundary).length < length * 0.7:
                continue
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            dx, dy = x2 - x1, y2 - y1
            nx, ny = dy, -dx
            if (mx - cx) * nx + (my - cy) * ny < 0:
                nx, ny = -nx, -ny
            if abs(ny) > abs(nx):
                d = "north" if ny > 0 else "south"
            else:
                d = "east" if nx > 0 else "west"
            exposures[d] += length
    except Exception:
        pass
    return exposures


def _room_union_boundary(rooms):
    try:
        return unary_union([r.polygon for r in rooms]).boundary
    except Exception:
        return None


def _geometry_score(rooms, brief, rules) -> float:
    non_circ = [r for r in rooms if r.room_type not in ("corridor", "parking")]
    if not non_circ:
        return 50.0
    room_rules = getattr(getattr(rules, "plot", None), "room_rules", {}) or {}
    scores = []
    for r in non_circ:
        rr = room_rules.get(r.room_type)
        target = float(getattr(rr, "preferred_area_m2", None)
                       or getattr(rr, "min_area_m2", None)
                       or _FALLBACK_TARGET.get(r.room_type, 12.0))
        size_ratio = min(1.0, r.area / target) if target > 0 else 1.0
        aspect = _aspect_ratio_score(r.polygon)
        scores.append(0.6 * size_ratio + 0.4 * aspect)
    base = sum(scores) / len(scores) * 100
    base -= 2.0 * _overlap_area(rooms) + 40.0 * _duplicate_count(rooms)
    # no-corridor penalty for larger programs (matches validator)
    if _habitable(rooms) > 4 and not _has_corridor(rooms):
        base -= 50.0
    return max(0.0, base)


def _daylight_score(rooms, envelope) -> float:
    if envelope is None:
        return 50.0
    non_circ = [r for r in rooms if r.room_type not in ("corridor", "parking")]
    if not non_circ:
        return 50.0
    boundary = _room_union_boundary(rooms) or envelope.boundary
    scores = []
    for r in non_circ:
        exp = _exterior_exposures(r, boundary)
        w = _DAYLIGHT_WEIGHTS.get(r.room_type,
            {"south": 0.5, "east": 0.5, "north": 0.5, "west": 0.3})
        weighted = sum(exp[d] * w[d] for d in exp)
        ideal = max(2.0, 0.5 * math.sqrt(max(r.area, 1.0)))
        scores.append(min(1.0, weighted / ideal))
    return sum(scores) / len(scores) * 100


def _openness_score(rooms, brief, envelope) -> float:
    score = 0.0
    if getattr(brief.preferences, "open_kitchen", False):
        kitchen = next((r for r in rooms if r.room_type == "kitchen"), None)
        living = next((r for r in rooms if r.room_type == "living"), None)
        if kitchen and living and kitchen.polygon.distance(living.polygon) < 0.15:
            score += 30
    built = sum(r.area for r in rooms if r.room_type != "parking")
    corridor = sum(r.area for r in rooms if r.room_type == "corridor")
    n_hab = _habitable(rooms)
    if built > 0:
        ratio = corridor / built
        if ratio <= 1e-6:
            if n_hab <= 3:
                score += 20  # tiny open plan — corridor optional
            # else: missing corridor gives no openness credit
        elif ratio <= 0.08: score += 35
        elif ratio <= 0.12: score += 25
        elif ratio <= 0.18: score += 15
        elif ratio <= 0.25: score += 5
    if envelope is not None:
        living = next((r for r in rooms if r.room_type == "living"), None)
        if living:
            boundary = _room_union_boundary(rooms) or envelope.boundary
            exp = _exterior_exposures(living, boundary)
            total = sum(exp.values())
            if total >= 5.0: score += 25
            elif total >= 3.0: score += 15
            elif total >= 1.5: score += 5
    return min(100.0, score)


def _modernity_score(rooms, brief) -> float:
    score = 15.0
    if (getattr(brief.preferences, "style", "") or "").lower() == "modern":
        score += 15
    if getattr(brief.preferences, "open_kitchen", False):
        score += 15
    non_circ = [r for r in rooms if r.room_type not in ("corridor", "parking")]
    if non_circ:
        aspects = []
        for r in non_circ:
            minx, miny, maxx, maxy = r.polygon.bounds
            w, h = maxx - minx, maxy - miny
            if min(w, h) > 0:
                aspects.append(max(w, h) / min(w, h))
        if aspects:
            avg = sum(aspects) / len(aspects)
            if avg <= 1.6: score += 30
            elif avg <= 2.2: score += 20
            elif avg <= 2.8: score += 10
    built = sum(r.area for r in rooms if r.room_type != "parking")
    corridor = sum(r.area for r in rooms if r.room_type == "corridor")
    n_hab = _habitable(rooms)
    if built > 0:
        ratio = corridor / built
        if ratio <= 1e-6:
            if n_hab <= 3:
                score += 10  # tiny open plan — ok
        elif ratio <= 0.10: score += 25
        elif ratio <= 0.15: score += 15
    return min(100.0, score)


def _circulation_score(rooms) -> float:
    built = sum(r.area for r in rooms if r.room_type != "parking")
    corridor = sum(r.area for r in rooms if r.room_type == "corridor")
    n_hab = _habitable(rooms)
    if built <= 0:
        return 50.0
    ratio = corridor / built
    if ratio <= 1e-6:
        if n_hab <= 3:
            return 65.0  # tiny open plan
        return 10.0  # no circulation path — serious flaw
    if ratio <= 0.08: return 100.0
    if ratio <= 0.12: return 90.0
    if ratio <= 0.15: return 75.0
    if ratio <= 0.20: return 55.0
    if ratio <= 0.25: return 35.0
    return 20.0


def _adjacency_score(rooms, brief, rules) -> float:
    extra = getattr(brief, "extra", None) or {}
    targets = extra.get("adjacency_targets") if isinstance(extra, dict) else None
    if targets is None:
        try:
            from .adjacency import build_adjacency_targets
            targets = build_adjacency_targets(brief, rules)
        except Exception:
            targets = []
    if not targets:
        return 100.0
    hits = _adjacency_hits(rooms, targets)
    return 100.0 * hits / len(targets)


def score_breakdown(rooms, brief, rules, envelope=None) -> Dict[str, float]:
    g = _geometry_score(rooms, brief, rules)
    d = _daylight_score(rooms, envelope)
    o = _openness_score(rooms, brief, envelope)
    m = _modernity_score(rooms, brief)
    c = _circulation_score(rooms)
    a = _adjacency_score(rooms, brief, rules)
    total = (_WEIGHTS["geometry"] * g + _WEIGHTS["daylight"] * d
             + _WEIGHTS["openness"] * o + _WEIGHTS["modernity"] * m
             + _WEIGHTS["circulation"] * c + _WEIGHTS["adjacency"] * a)
    return {
        "geometry": round(g, 1), "daylight": round(d, 1),
        "openness": round(o, 1), "modernity": round(m, 1),
        "circulation": round(c, 1), "adjacency": round(a, 1),
        "total": round(total, 2),
    }


def score_room_set(rooms, brief, rules, envelope=None) -> float:
    return score_breakdown(rooms, brief, rules, envelope=envelope)["total"]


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

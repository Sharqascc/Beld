from __future__ import annotations
from itertools import combinations
from typing import List

from shapely.ops import unary_union

from beld.models import FloorPlan

_FORBIDDEN_DOOR_PAIRS = {
    frozenset({"kitchen", "bathroom"}),
    frozenset({"kitchen", "bedroom"}),
    frozenset({"living", "bathroom"}),
    frozenset({"dining", "bathroom"}),
    frozenset({"bedroom", "dining"}),
    frozenset({"bedroom", "bedroom"}),
    frozenset({"living", "parking"}),
    frozenset({"kitchen", "parking"}),
    frozenset({"dining", "parking"}),
}
_MAX_DOORS_CAP = {"parking": 1, "bathroom": 1, "bedroom": 2}


def validate_layout(plan: FloorPlan) -> List[str]:
    issues: List[str] = []
    rooms = getattr(plan, "rooms", []) or []

    # 1. No overlaps
    for a, b in combinations(rooms, 2):
        try:
            inter = a.polygon.intersection(b.polygon).area
        except Exception:
            continue
        if inter > 1e-6:
            issues.append(f"overlap {a.id} x {b.id}: {inter:.2f} m2")

    # 2. No duplicate polygons
    dups = sum(1 for a, b in combinations(rooms, 2)
               if a.polygon.equals(b.polygon))
    if dups:
        issues.append(f"{dups} duplicate room polygon(s)")

    # 3. Union equals sum
    if rooms:
        total = sum(r.polygon.area for r in rooms)
        try:
            union_area = unary_union([r.polygon for r in rooms]).area
        except Exception:
            union_area = total
        if total - union_area > 1e-6:
            issues.append(f"rooms double-count {total - union_area:.2f} m2")

    # 4. Aspect sanity (skip corridor)
    for r in rooms:
        if r.room_type == "corridor":
            continue
        minx, miny, maxx, maxy = r.polygon.bounds
        w, h = maxx - minx, maxy - miny
        if min(w, h) > 0 and max(w, h) / min(w, h) > 4.0:
            issues.append(f"{r.id} aspect {max(w,h)/min(w,h):.1f}:1 (strip)")

    # 5. Corridor required when rooms > 2
    non_circ = [r for r in rooms
                if r.room_type not in ("corridor", "parking", "entry",
                                       "hallway", "entrance")]
    has_circ = any(r.room_type in ("corridor", "hallway", "entrance")
                   for r in rooms)
    if len(non_circ) > 4 and not has_circ:
        issues.append("no corridor: rooms have no circulation path")

    # 6. Door topology: no forbidden room pair
    room_map = {r.id: r for r in rooms}
    for door in getattr(plan, "doors", []) or []:
        if getattr(door, "is_exterior", False):
            continue
        ra = room_map.get(getattr(door, "room_a", None))
        rb = room_map.get(getattr(door, "room_b", None))
        if ra and rb:
            pair = frozenset({ra.room_type, rb.room_type})
            if pair in _FORBIDDEN_DOOR_PAIRS:
                issues.append(
                    f"forbidden door {ra.room_type}-{rb.room_type} "
                    f"on {door.wall_id}"
                )

    # 6b. Door count caps per room
    door_counts: dict = {}
    for door in getattr(plan, "doors", []) or []:
        if getattr(door, "is_exterior", False):
            continue
        for rid in (getattr(door, "room_a", None), getattr(door, "room_b", None)):
            if rid:
                door_counts[rid] = door_counts.get(rid, 0) + 1
    for rid, count in door_counts.items():
        r = room_map.get(rid)
        if r and r.room_type in _MAX_DOORS_CAP:
            cap = _MAX_DOORS_CAP[r.room_type]
            if count > cap:
                issues.append(f"{r.room_type} {rid} has {count} doors (cap {cap})")

    # 6c. Parking must have a street gate and no windows
    room_map2 = {r.id: r for r in rooms}
    for r in rooms:
        if r.room_type != "parking":
            continue
        gates = [d for d in getattr(plan, "doors", []) or []
                 if getattr(d, "is_exterior", False)
                 and r.id in (getattr(d, "room_a", None), getattr(d, "room_b", None))]
        if not gates:
            issues.append(f"{r.id} parking has no street gate")
        else:
            widest = max(g.width for g in gates)
            if widest < 2.2:
                issues.append(f"{r.id} parking gate too narrow ({widest:.2f} m)")
        wins = [w for w in getattr(plan, "windows", []) or []
                if getattr(w, "room", None) == r.id]
        if wins:
            issues.append(f"{r.id} parking has {len(wins)} window(s) (should be gate only)")

    # 7. Wet room exterior ventilation
    if rooms:
        try:
            union = unary_union([r.polygon for r in rooms])
            ux0, uy0, ux1, uy1 = union.bounds
        except Exception:
            ux0 = None
        if ux0 is not None:
            for r in rooms:
                if r.room_type != "bathroom":
                    continue
                x0, y0, x1, y1 = r.polygon.bounds
                touches = (abs(x0 - ux0) < 1e-3 or abs(y0 - uy0) < 1e-3
                           or abs(x1 - ux1) < 1e-3 or abs(y1 - uy1) < 1e-3)
                if not touches:
                    issues.append(f"{r.id} bathroom has no exterior wall")

    return issues

"""Room schedule: per-room W x D x area x windows x orientation."""
from dataclasses import dataclass, field, asdict
from typing import List


@dataclass
class RoomScheduleEntry:
    name: str
    type: str
    width_m: float
    depth_m: float
    area_m2: float
    windows: int = 0
    orientation: str = ""


@dataclass
class RoomSchedule:
    entries: List[RoomScheduleEntry] = field(default_factory=list)

    @property
    def total_area(self):
        return sum(e.area_m2 for e in self.entries)

    def to_dict(self):
        return {
            "total_area_m2": round(self.total_area, 2),
            "n_rooms": len(self.entries),
            "entries": [asdict(e) for e in self.entries],
        }


def _orientation(room, boundary):
    if not boundary:
        return ""
    poly = getattr(room, "polygon", None)
    if poly is None:
        return ""
    cx, cy = poly.centroid.x, poly.centroid.y
    xs = [p[0] for p in boundary]
    ys = [p[1] for p in boundary]
    pcx, pcy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    dx, dy = cx - pcx, cy - pcy
    if abs(dx) > abs(dy):
        return "E" if dx > 0 else "W"
    return "N" if dy > 0 else "S"


def build_schedule(plan, brief=None):
    meta = getattr(plan, "metadata", None) or {}
    boundary = meta.get("plot_boundary")
    sched = RoomSchedule()
    for room in getattr(plan, "rooms", []) or []:
        poly = getattr(room, "polygon", None)
        if poly is None:
            continue
        b = poly.bounds
        kind = _room_kind(room)
        nm = _room_name(room, kind)
        sched.entries.append(RoomScheduleEntry(
            name=nm,
            type=kind or "unknown",
            width_m=round(b[2] - b[0], 2),
            depth_m=round(b[3] - b[1], 2),
            area_m2=round(poly.area, 2),
            windows=getattr(room, "window_count", 0) or getattr(room, "windows", 0),
            orientation=_orientation(room, boundary),
        ))
    # disambiguate duplicate names using the numeric suffix in room.id ("Living_1" -> 1)
    from collections import defaultdict
    by_name = defaultdict(list)
    for e in sched.entries:
        by_name[e.name].append(e)
    for nm, group in by_name.items():
        if len(group) < 2:
            continue
        for idx, e in enumerate(group, 1):
            e.name = f"{nm} {idx}"
    return sched


def attach_schedule(plan, brief=None):
    s = build_schedule(plan, brief)
    if getattr(plan, "metadata", None) is None:
        plan.metadata = {}
    plan.metadata["room_schedule"] = s.to_dict()
    return plan.metadata["room_schedule"]


# ---- room kind / name lookup (robust across Room variants) ----
_KIND_ATTRS = ("type", "room_type", "kind", "function", "use", "category", "label")
_NAME_ATTRS = ("name", "title", "label")


def _room_kind(room):
    """Best-effort room kind: attr, then dict, then geometry fallback."""
    for a in _KIND_ATTRS:
        v = getattr(room, a, None)
        if v:
            return str(v).lower()
    if isinstance(room, dict):
        for a in _KIND_ATTRS:
            if room.get(a):
                return str(room[a]).lower()
    md = getattr(room, "metadata", None)
    if isinstance(md, dict):
        for a in _KIND_ATTRS:
            if md.get(a):
                return str(md[a]).lower()
    # geometry fallback — only for unambiguous shapes
    poly = getattr(room, "polygon", None)
    if poly is not None and getattr(poly, "area", 0) > 0:
        b = poly.bounds
        w, d = b[2] - b[0], b[3] - b[1]
        mdim, ldim = min(w, d), max(w, d)
        area = poly.area
        if mdim <= 1.3 and ldim >= 4.0:
            return "corridor"
        if mdim <= 1.5 and area <= 5.0:
            return "bathroom"
        if 2.2 <= mdim <= 2.8 and 4.5 <= ldim <= 5.5:
            return "parking"
    return ""


def _room_name(room, kind=""):
    for a in _NAME_ATTRS:
        v = getattr(room, a, None)
        if v:
            return str(v)
    if isinstance(room, dict):
        for a in _NAME_ATTRS:
            if room.get(a):
                return str(room[a])
    return (kind or "room").capitalize()

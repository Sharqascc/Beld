"""
beld.openings — Door and window placement strategies.
"""

from __future__ import annotations
import math
from typing import Dict, List, Optional, Tuple

from beld.models import Door, Room, WallSegment, Window
from beld.geometry import (
    OccupiedList,
    interval_free,
    mark_interval,
    point_on_segment,
    point_to_t,
)


# ===========================================================================
# Priority table + door topology
# ===========================================================================

_ROOM_PRIORITY: Dict[str, int] = {
    "kitchen": 10, "living": 9, "dining": 8, "entrance": 8,
    "bedroom": 7, "bathroom": 6, "office": 6, "study": 6,
    "hallway": 5, "utility": 4, "mudroom": 4, "laundry": 4,
    "closet": 3, "storage": 3, "pantry": 3,
}

_ALLOWED_INTERIOR_PAIRS = {
    frozenset({"living", "corridor"}),
    frozenset({"kitchen", "corridor"}),
    frozenset({"dining", "corridor"}),
    frozenset({"bedroom", "corridor"}),
    frozenset({"bathroom", "corridor"}),
    frozenset({"corridor", "corridor"}),
    frozenset({"corridor", "entry"}),
    frozenset({"corridor", "entrance"}),
    frozenset({"corridor", "hallway"}),
    frozenset({"corridor", "parking"}),
    frozenset({"corridor", "utility"}),
    frozenset({"living", "kitchen"}),
    frozenset({"living", "dining"}),
    frozenset({"kitchen", "dining"}),
    frozenset({"living", "hallway"}),
    frozenset({"kitchen", "hallway"}),
    frozenset({"bedroom", "bathroom"}),
    frozenset({"bedroom", "hallway"}),
    frozenset({"living", "entry"}),
    frozenset({"living", "entrance"}),
    frozenset({"entry", "parking"}),
    frozenset({"entry", "entrance"}),
    frozenset({"entry", "hallway"}),
    frozenset({"living", "bedroom"}),
    frozenset({"bathroom", "hallway"}),
    frozenset({"hallway", "utility"}),
}

_FORBIDDEN_INTERIOR_PAIRS = {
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

_MAX_DOORS_PER_ROOM = {
    "parking": 1, "bathroom": 1, "bedroom": 2, "kitchen": 2,
    "living": 3, "dining": 2, "corridor": 10, "hallway": 6,
    "entry": 2, "entrance": 2, "utility": 1, "store": 1,
    "study": 2, "office": 2,
}


def room_priority(room_type: str) -> int:
    return _ROOM_PRIORITY.get(room_type.lower(), 5)


def _max_doors(room_type: str) -> int:
    return _MAX_DOORS_PER_ROOM.get((room_type or "").lower(), 2)


def is_interior_door_allowed(room_a_type: str, room_b_type: str) -> bool:
    pair = frozenset({(room_a_type or "").lower(), (room_b_type or "").lower()})
    if pair in _FORBIDDEN_INTERIOR_PAIRS:
        return False
    return pair in _ALLOWED_INTERIOR_PAIRS


# ===========================================================================
# Interior door placement
# ===========================================================================

def _make_door(seg: WallSegment, center_t: float, width: float) -> Door:
    half_t = (width / 2) / seg.length
    cx, cy = point_on_segment(seg, center_t)
    hx, hy = point_on_segment(seg, center_t - half_t)
    return Door(
        wall_id=seg.wall_id,
        center=(cx, cy),
        width=width,
        room_a=seg.room_a,
        room_b=seg.room_b,
        wall_angle=seg.angle,
        swing_side="right",
        swing_radius=width,
        hinge_point=(hx, hy),
        open_angle_deg=90.0,
        door_type="interior_swing",
        is_exterior=False,
    )


def _try_place_door(
    seg: WallSegment,
    width: float = 0.9,
    end_clearance: float = 0.35,
    min_wall_length: float = 1.5,
) -> Optional[Door]:
    if seg.exterior or not seg.room_a or not seg.room_b:
        return None

    needed_standard = max(width + 2 * end_clearance, min_wall_length)
    needed_tight = width + 0.2

    if seg.length >= needed_standard:
        clear_t = end_clearance / seg.length
        half_t = (width / 2) / seg.length
        for center_t in (0.5, 0.33, 0.67):
            if center_t - half_t < clear_t or center_t + half_t > 1 - clear_t:
                continue
            return _make_door(seg, center_t, width)
        return None

    if seg.length >= needed_tight:
        tight_clear = (seg.length - width) / 2 / seg.length
        half_t = (width / 2) / seg.length
        center_t = 0.5
        if center_t - half_t < tight_clear - 1e-9:
            return None
        if center_t + half_t > 1 - tight_clear + 1e-9:
            return None
        return _make_door(seg, center_t, width)

    return None


def place_interior_doors(
    walls: List[WallSegment],
    room_map: Dict[str, Room],
    door_width: float = 0.9,
) -> Tuple[List[Door], OccupiedList]:
    occupied: OccupiedList = []
    doors: List[Door] = []
    seen_connections: set = set()
    door_counts: Dict[str, int] = {}

    connections: Dict[Tuple[str, str], List[WallSegment]] = {}
    for seg in walls:
        if not seg.exterior and seg.room_a and seg.room_b:
            key = tuple(sorted((seg.room_a, seg.room_b)))
            connections.setdefault(key, []).append(seg)

    def pair_allowed(a_id: str, b_id: str) -> bool:
        ra = room_map.get(a_id)
        rb = room_map.get(b_id)
        if not ra or not rb:
            return False
        return is_interior_door_allowed(ra.room_type, rb.room_type)

    def has_capacity(rid: str) -> bool:
        r = room_map.get(rid)
        if not r:
            return False
        return door_counts.get(rid, 0) < _max_doors(r.room_type)

    ranked = sorted(
        connections.items(),
        key=lambda kv: max(
            room_priority(room_map[kv[0][0]].room_type)
            if kv[0][0] in room_map else 5,
            room_priority(room_map[kv[0][1]].room_type)
            if kv[0][1] in room_map else 5,
        ),
        reverse=True,
    )

    for (room_a, room_b), segs in ranked:
        if (room_a, room_b) in seen_connections:
            continue
        if not pair_allowed(room_a, room_b):
            continue
        if not has_capacity(room_a) or not has_capacity(room_b):
            continue

        best = max(segs, key=lambda s: s.length)
        door = _try_place_door(best, width=door_width)
        if not door:
            continue
        ct = point_to_t(best, door.center)
        ht = (door.width / 2) / best.length
        if not interval_free(occupied, best.wall_id, ct - ht, ct + ht):
            continue
        doors.append(door)
        mark_interval(occupied, best.wall_id, ct - ht, ct + ht, "door")
        door_counts[room_a] = door_counts.get(room_a, 0) + 1
        door_counts[room_b] = door_counts.get(room_b, 0) + 1
        seen_connections.add((room_a, room_b))

    return doors, occupied


# ===========================================================================
# Exterior door placement
# ===========================================================================

_EXT_DOOR_PRIORITY = {
    "entry": 10, "entrance": 10, "porch": 9, "foyer": 9,
    "living": 8, "corridor": 7, "hallway": 7, "dining": 6,
    "kitchen": 4, "parking": 3, "bedroom": 2, "bathroom": 1,
}


def _room_type_for_wall(seg: WallSegment, room_map: Optional[Dict[str, Room]]) -> str:
    if not room_map:
        return ""
    for rid in (seg.room_a, seg.room_b):
        if rid and rid in room_map:
            return (room_map[rid].room_type or "").lower()
    return ""


def place_exterior_door(
    exterior_walls: List[WallSegment],
    occupied: OccupiedList,
    room_map: Optional[Dict[str, Room]] = None,
    width: float = 0.9,
    min_wall_length: float = 2.0,
) -> Optional[Door]:
    candidates = [w for w in exterior_walls if w.length >= min_wall_length]
    if not candidates:
        return None

    def wall_key(w: WallSegment):
        rt = _room_type_for_wall(w, room_map)
        return (_EXT_DOOR_PRIORITY.get(rt, 2), w.length)

    seg = max(candidates, key=wall_key)
    cx, cy = seg.midpoint
    half_t = (width / 2) / seg.length
    hx, hy = point_on_segment(seg, 0.5 - half_t)

    door = Door(
        wall_id=seg.wall_id,
        center=(cx, cy),
        width=width,
        room_a=seg.room_a,
        room_b=None,
        wall_angle=seg.angle,
        swing_side="right",
        swing_radius=width,
        hinge_point=(hx, hy),
        open_angle_deg=90.0,
        door_type="exterior_swing",
        is_exterior=True,
    )
    ct = point_to_t(seg, (cx, cy))
    mark_interval(occupied, seg.wall_id, ct - half_t, ct + half_t, "exterior_door")
    return door


# ===========================================================================
# Vehicle gate placement (parking rooms)
# ===========================================================================

def _wall_side_of(seg: WallSegment, room) -> str:
    cx, cy = room.polygon.centroid.x, room.polygon.centroid.y
    mx, my = seg.midpoint
    dx, dy = mx - cx, my - cy
    if abs(dx) > abs(dy):
        return "east" if dx > 0 else "west"
    return "north" if dy > 0 else "south"


def place_parking_gates(
    exterior_walls: List[WallSegment],
    occupied: OccupiedList,
    room_map: Dict[str, Room],
    road_side: Optional[str] = None,
    gate_width: float = 2.4,
) -> List[Door]:
    """Place one wide vehicle gate on the street-facing wall of each parking room."""
    gates: List[Door] = []

    parking_rooms = [(rid, r) for rid, r in room_map.items()
                     if (r.room_type or "").lower() == "parking"]

    for rid, room in parking_rooms:
        cand = [w for w in exterior_walls if rid in (w.room_a, w.room_b)]
        if not cand:
            try:
                from shapely.geometry import Point
                cand = [w for w in exterior_walls
                        if room.polygon.boundary.distance(Point(w.midpoint)) < 0.1]
            except Exception:
                cand = []
        if not cand:
            continue

        def _key(w):
            side = _wall_side_of(w, room)
            road_mismatch = 0
            if road_side:
                road_mismatch = 0 if side == road_side.lower() else 1
            return (road_mismatch, w.length, -w.midpoint[1])

        cand.sort(key=_key)

        for seg in cand:
            width = min(gate_width, seg.length - 0.2)
            if width < 1.5:
                continue
            ct = 0.5
            half_t = (width / 2) / seg.length
            if not interval_free(occupied, seg.wall_id, ct - half_t, ct + half_t):
                continue

            cx, cy = point_on_segment(seg, ct)
            hx, hy = point_on_segment(seg, max(0.0, ct - half_t))
            gate = Door(
                wall_id=seg.wall_id, center=(cx, cy), width=width,
                room_a=seg.room_a, room_b=seg.room_b,
                wall_angle=seg.angle, swing_side="right", swing_radius=width,
                hinge_point=(hx, hy), open_angle_deg=90.0,
                door_type="vehicle_gate", is_exterior=True,
            )
            gates.append(gate)
            mark_interval(occupied, seg.wall_id, ct - half_t, ct + half_t, "vehicle_gate")
            break

    return gates




# ===========================================================================
# Window placement
# ===========================================================================

_DEFAULT_WINDOW_WIDTHS: Dict[str, float] = {
    "living": 1.8, "dining": 1.8, "kitchen": 1.5, "bedroom": 1.5,
    "office": 1.5, "study": 1.5, "bathroom": 1.0, "closet": 0.8, "hallway": 1.0,
}


def place_windows_on_wall(
    seg: WallSegment,
    room_type: Optional[str],
    width_by_room_type: Optional[Dict[str, float]] = None,
    end_clearance: float = 0.4,
    max_windows: int = 2,
) -> List[Window]:
    if not seg.exterior:
        return []
    if (room_type or "").lower() in ("parking", "entry"):
        return []

    widths = {**_DEFAULT_WINDOW_WIDTHS, **(width_by_room_type or {})}
    w = widths.get(room_type or "", 1.2)

    usable = seg.length - 2 * end_clearance
    if usable < w:
        if room_type == "bathroom" and seg.length >= w + 0.2:
            end_clearance = max(0.1, (seg.length - w) / 2)
            usable = seg.length - 2 * end_clearance
        if usable < w:
            return []

    min_spacing = 0.3
    n = min(int((usable + min_spacing) / (w + min_spacing)), max_windows)
    if usable < 2.0:
        n = min(n, 1)
    if n == 0:
        return []

    if n == 1:
        ts = [0.5]
    else:
        span = 1 - 2 * (end_clearance / seg.length)
        ts = [
            end_clearance / seg.length + span / (n + 1) * (i + 1)
            for i in range(n)
        ]

    room = seg.room_a or seg.room_b
    return [
        Window(
            wall_id=seg.wall_id,
            center=point_on_segment(seg, t),
            width=w,
            room=room,
            room_type=room_type,
            sill_height=0.9,
            height=1.2,
            wall_angle=seg.angle,
            window_type="casement",
            glazing="double_pane",
        )
        for t in ts
        if 0 < t < 1
    ]


# ===========================================================================
# Orchestrator
# ===========================================================================

class OpeningPlacer:
    def __init__(
        self,
        door_width: float = 0.9,
        exterior_door_width: float = 0.9,
        width_by_room_type: Optional[Dict[str, float]] = None,
        add_exterior_door: bool = True,
        max_windows_per_wall: int = 2,
    ):
        self.door_width = door_width
        self.exterior_door_width = exterior_door_width
        self.width_by_room_type = width_by_room_type
        self.add_exterior_door = add_exterior_door
        self.max_windows_per_wall = max_windows_per_wall

    def place(
        self,
        exterior_walls: List[WallSegment],
        interior_walls: List[WallSegment],
        room_map: Dict[str, Room],
        road_side: Optional[str] = None,
    ) -> Tuple[List[Door], List[Window]]:
        # 1. Interior doors
        doors, occupied = place_interior_doors(
            interior_walls, room_map, door_width=self.door_width
        )

        # 2. Pedestrian exterior door (front door)
        if self.add_exterior_door:
            ext_door = place_exterior_door(
                exterior_walls, occupied, room_map=room_map,
                width=self.exterior_door_width,
            )
            if ext_door:
                doors.append(ext_door)

        # 2b. Vehicle gates on parking rooms (street-facing)
        gates = place_parking_gates(
            exterior_walls, occupied, room_map, road_side=road_side
        )
        doors.extend(gates)

        # 3. Windows
        windows: List[Window] = []
        for seg in exterior_walls:
            rt = _room_type_for_wall(seg, room_map) or None
            proposed = place_windows_on_wall(
                seg, rt, self.width_by_room_type,
                max_windows=self.max_windows_per_wall,
            )
            placed_here = 0
            for win in proposed:
                ct = point_to_t(seg, win.center)
                ht = (win.width / 2) / seg.length
                if interval_free(occupied, seg.wall_id, ct - ht, ct + ht):
                    windows.append(win)
                    mark_interval(occupied, seg.wall_id, ct - ht, ct + ht, "window")
                    placed_here += 1
            # Fallback: if all standard positions collided (e.g. a centered
            # exterior door ate the middle of the wall), try shifted and/or
            # narrower positions so the room still gets a window.
            if placed_here == 0 and proposed:
                proto = proposed[0]
                w_base = proto.width
                for t_cand in (0.2, 0.8, 0.3, 0.7, 0.25, 0.75, 0.15, 0.85, 0.1, 0.9):
                    ht = (w_base / 2) / seg.length
                    if t_cand - ht < 0.02 or t_cand + ht > 0.98:
                        continue
                    if interval_free(occupied, seg.wall_id, t_cand - ht, t_cand + ht):
                        new_win = Window(
                            wall_id=proto.wall_id,
                            center=point_on_segment(seg, t_cand),
                            width=w_base, room=proto.room,
                            room_type=proto.room_type,
                            sill_height=proto.sill_height, height=proto.height,
                            wall_angle=proto.wall_angle,
                            window_type=proto.window_type, glazing=proto.glazing,
                        )
                        windows.append(new_win)
                        mark_interval(occupied, seg.wall_id, t_cand - ht, t_cand + ht, "window")
                        placed_here += 1
                        break
                if placed_here == 0:
                    for w_try in (w_base * 0.75, w_base * 0.6, 0.9, 0.8):
                        ht = (w_try / 2) / seg.length
                        for t_cand in (0.2, 0.8, 0.3, 0.7):
                            if t_cand - ht < 0.02 or t_cand + ht > 0.98:
                                continue
                            if interval_free(occupied, seg.wall_id, t_cand - ht, t_cand + ht):
                                new_win = Window(
                                    wall_id=proto.wall_id,
                                    center=point_on_segment(seg, t_cand),
                                    width=w_try, room=proto.room,
                                    room_type=proto.room_type,
                                    sill_height=proto.sill_height, height=proto.height,
                                    wall_angle=proto.wall_angle,
                                    window_type=proto.window_type, glazing=proto.glazing,
                                )
                                windows.append(new_win)
                                mark_interval(occupied, seg.wall_id, t_cand - ht, t_cand + ht, "window")
                                placed_here += 1
                                break
                        if placed_here > 0:
                            break

        return doors, windows

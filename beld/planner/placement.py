from __future__ import annotations
from itertools import combinations
from typing import Dict, List, Optional, Tuple

from shapely.geometry import Polygon

from beld.models import Room
from .graph import graph_order

DEFAULT_TARGET: Dict[str, float] = {
    "living": 20.0, "dining": 12.0, "kitchen": 10.0,
    "bedroom": 14.0, "bathroom": 5.0, "utility": 4.0,
    "study": 8.0, "store": 4.0,
}
DEFAULT_MIN_DEPTH: Dict[str, float] = {
    "living": 3.0, "dining": 2.8, "kitchen": 2.4,
    "bedroom": 2.7, "bathroom": 1.5, "utility": 1.5,
    "corridor": 1.2,
}
CIRCULATION = 1.15
CORRIDOR_W = 1.2


def _area_by_type(brief, rules) -> Dict[str, float]:
    room_rules = getattr(getattr(rules, "plot", None), "room_rules", {}) or {}
    out: Dict[str, float] = {}
    for req in brief.rooms:
        rr = room_rules.get(req.type)
        pref = (getattr(req, "preferred_area_m2", None)
                or getattr(rr, "preferred_area_m2", None))
        if pref:
            target = float(pref)
        else:
            mins = [float(x) for x in (
                getattr(req, "min_area_m2", None),
                getattr(rr, "min_area_m2", None),
            ) if x]
            target = max(mins + [float(DEFAULT_TARGET.get(req.type, 12.0))])
        out[req.type] = target
    return out


def _sequence(brief, adjacency_targets) -> List[str]:
    counts = {r.type: r.count for r in brief.rooms}
    seq: List[str] = []
    if adjacency_targets:
        try:
            order = list(graph_order(counts, adjacency_targets))
        except Exception:
            order = list(counts.keys())
        for rt in order:
            seq.extend([rt] * counts.get(rt, 0))
        for rt in counts:
            if rt not in order:
                seq.extend([rt] * counts[rt])
    if len(seq) != sum(counts.values()):
        seq = [r.type for r in brief.rooms for _ in range(r.count)]
    return seq


def place_rooms(usable: Polygon, brief, rules,
                orientation: str = "horizontal",
                adjacency_targets: Optional[List[Tuple[str, str]]] = None,
                corridor_w: float = CORRIDOR_W) -> List[Room]:
    if usable.is_empty:
        return []

    areas = _area_by_type(brief, rules)
    seq_types = _sequence(brief, adjacency_targets)
    total_target = sum(areas[t] for t in seq_types) or 1.0
    built = min(usable.area, total_target * CIRCULATION)
    scale = built / total_target
    seq = [(t, areas[t] * scale) for t in seq_types]

    minx, miny, maxx, maxy = usable.bounds
    W, H = maxx - minx, maxy - miny
    if W <= 0 or H <= 0:
        return []

    horizontal = (orientation != "vertical")
    pack_span = W if horizontal else H
    stack_span = H if horizontal else W
    n = len(seq)

    def best_config(d):
        # enforce per-type minimum depth
        for t in seq_types:
            if d < DEFAULT_MIN_DEPTH.get(t, 0) - 1e-9:
                return None
        widths = [a / d for _, a in seq]
        if any(w > pack_span + 1e-9 for w in widths):
            return None
        best = None
        max_r = min(4, n)
        for r in range(1, max_r + 1):
            total_depth = r * d + (r - 1) * corridor_w
            if total_depth > stack_span + 1e-9:
                continue
            for cuts in combinations(range(1, n), r - 1):
                bounds = (0,) + cuts + (n,)
                row_w = [sum(widths[bounds[i]:bounds[i + 1]])
                         for i in range(r)]
                if any(w > pack_span + 1e-9 for w in row_w):
                    continue
                if r == 1:
                    corridor_area = 0.0
                else:
                    corridor_area = sum(
                        max(row_w[i], row_w[i + 1])
                        for i in range(r - 1)) * corridor_w
                key = (round(corridor_area, 3), max(row_w), r)
                if best is None or key < best[0]:
                    best = (key, cuts)
        return best

    candidates = []
    for i in range(20, 401):
        d = stack_span * i / 400.0
        cfg = best_config(d)
        if cfg is None:
            continue
        key, cuts = cfg
        widths = [a / d for _, a in seq]
        worst = max(max(d / w, w / d) for w in widths)
        candidates.append(((round(worst, 3),) + key, d, cuts))

    if not candidates:
        d = stack_span
        widths = [a / d for _, a in seq]
        total_w = sum(widths)
        if total_w > pack_span + 1e-9:
            f = pack_span / total_w
            widths = [w * f for w in widths]
        return _build_rows(minx, miny, maxx, maxy, d, widths, seq_types,
                           None, horizontal, corridor_w)

    candidates.sort(key=lambda x: x[0])
    _, d, cuts = candidates[0]
    widths = [a / d for _, a in seq]
    return _build_rows(minx, miny, maxx, maxy, d, widths, seq_types,
                       cuts, horizontal, corridor_w)


def _build_rows(minx, miny, maxx, maxy, d, widths, seq_types, cuts,
                horizontal, corridor_w):
    n = len(widths)
    if cuts is None:
        chunks = [list(range(n))]
    else:
        bounds = (0,) + cuts + (n,)
        chunks = [list(range(bounds[i], bounds[i + 1]))
                  for i in range(len(bounds) - 1)]

    rooms: List[Room] = []
    if horizontal:
        y = maxy
        for row_i, chunk in enumerate(chunks):
            x = minx
            for idx in chunk:
                t = seq_types[idx]
                w = widths[idx]
                poly = Polygon([(x, y - d), (x + w, y - d),
                                (x + w, y), (x, y)])
                rooms.append(Room(f"{t.title()}_{len(rooms) + 1}", poly, t,
                                  float(poly.area)))
                x += w
            y -= d
            if row_i < len(chunks) - 1:
                this_w = sum(widths[i] for i in chunk)
                next_w = sum(widths[i] for i in chunks[row_i + 1])
                cw = min(max(this_w, next_w), maxx - minx)
                corr = Polygon([(minx, y - corridor_w),
                                (minx + cw, y - corridor_w),
                                (minx + cw, y), (minx, y)])
                rooms.append(Room(f"Corridor_{row_i + 1}", corr, "corridor",
                                  float(corr.area)))
                y -= corridor_w
    else:
        x = minx
        for row_i, chunk in enumerate(chunks):
            y = maxy
            for idx in chunk:
                t = seq_types[idx]
                w = widths[idx]
                poly = Polygon([(x, y - w), (x + d, y - w),
                                (x + d, y), (x, y)])
                rooms.append(Room(f"{t.title()}_{len(rooms) + 1}", poly, t,
                                  float(poly.area)))
                y -= w
            x += d
            if row_i < len(chunks) - 1:
                this_h = sum(widths[i] for i in chunk)
                next_h = sum(widths[i] for i in chunks[row_i + 1])
                ch = min(max(this_h, next_h), maxy - miny)
                corr = Polygon([(x, maxy - ch),
                                (x + corridor_w, maxy - ch),
                                (x + corridor_w, maxy), (x, maxy)])
                rooms.append(Room(f"Corridor_{row_i + 1}", corr, "corridor",
                                  float(corr.area)))
                x += corridor_w
    return rooms

from __future__ import annotations
from typing import List, Optional, Tuple

from shapely.geometry import Polygon

from beld.pipeline import FloorPlanPipeline
from .compute_envelope import compute_buildable_envelope
from .scorer import score_breakdown, score_plan
from .adjacency import build_adjacency_targets
from .allocator import allocate_rooms
from .constraints import check_basic_constraints
from .graph import build_spatial_graph
from .compliance import check_compliance
from beld.brief.schema import LayoutBrief
from beld.rules.schema import RuleProfile


def _boundary_for_brief(brief: LayoutBrief):
    if brief.site.plot_boundary:
        return brief.site.plot_boundary
    side = (brief.site.plot_area_m2 or 500) ** 0.5
    return [(0, 0), (side, 0), (side, side), (0, side)]


def _envelope_for(brief, rules, boundary=None):
    boundary = boundary or _boundary_for_brief(brief)
    env = compute_buildable_envelope(boundary, {
        "front": rules.plot.front_setback_m,
        "rear": rules.plot.rear_setback_m,
        "side": rules.plot.side_setback_m,
    })
    return env if not env.is_empty else Polygon(boundary)


def _signature(rooms) -> tuple:
    sig = []
    for r in sorted(rooms, key=lambda x: (x.room_type,
                                           round(x.polygon.bounds[0], 1),
                                           round(x.polygon.bounds[1], 1))):
        b = r.polygon.bounds
        sig.append((r.room_type,
                    round(b[0], 1), round(b[1], 1),
                    round(b[2] - b[0], 1), round(b[3] - b[1], 1)))
    return tuple(sig)


def generate_layout_candidates(brief: LayoutBrief, rules: RuleProfile,
                               n: int = 4, plot_boundary=None
                               ) -> List[Tuple[str, list, float]]:
    boundary = plot_boundary or _boundary_for_brief(brief)
    envelope = _envelope_for(brief, rules, boundary)

    counts = {r.type: r.count for r in brief.rooms}
    adjacency_targets = build_adjacency_targets(brief, rules)
    graph = build_spatial_graph(counts, adjacency_targets)

    try:
        brief.extra = dict(brief.extra or {})
        brief.extra["adjacency_targets"] = adjacency_targets
    except Exception:
        pass

    configs = []
    for orientation in ("horizontal", "vertical"):
        for ordering in ("adjacency", "brief", "zones"):
            for force_rows in (None, 2, 3):
                configs.append((orientation, ordering, force_rows))

    seen = set()
    candidates = []
    for orientation, ordering, force_rows in configs:
        try:
            rooms = allocate_rooms(envelope, brief, rules,
                                   orientation=orientation,
                                   ordering=ordering,
                                   force_rows=force_rows)
        except Exception:
            continue
        if not rooms or len(rooms) < 2:
            continue
        sig = _signature(rooms)
        if sig in seen:
            continue
        seen.add(sig)

        bd = score_breakdown(rooms, brief, rules, envelope=envelope)
        score = bd["total"]
        name = f"{ordering}-{orientation}"
        if force_rows:
            name += f"-{force_rows}row"
        candidates.append((name, rooms, score))

    candidates.sort(key=lambda x: x[2], reverse=True)
    return candidates[:n]


def generate_layout_options(brief: LayoutBrief, rules: RuleProfile,
                            n: int = 6) -> List[dict]:
    """Return ranked candidate dicts with breakdowns (for designers/users)."""
    boundary = _boundary_for_brief(brief)
    envelope = _envelope_for(brief, rules, boundary)
    cands = generate_layout_candidates(brief, rules, n=n, plot_boundary=boundary)

    options = []
    for name, rooms, score in cands:
        options.append({
            "name": name,
            "rooms": rooms,
            "score": score,
            "breakdown": score_breakdown(rooms, brief, rules, envelope=envelope),
        })
    return options


def generate_layout(brief: LayoutBrief, rules: RuleProfile):
    constraint_report = check_basic_constraints(brief, rules)
    candidates = generate_layout_candidates(brief, rules, n=6)
    if not candidates:
        raise ValueError("No candidate layouts generated")

    best_name, rooms, score = candidates[0]
    boundary = _boundary_for_brief(brief)
    envelope = _envelope_for(brief, rules, boundary)

    pipeline = FloorPlanPipeline(validate=True)
    pipeline.road_side = getattr(brief.site, "road_side", None) or "north"
    plan = pipeline.run(rooms)

    # open_kitchen: drop the wall (and any door/window on it) between Living + Kitchen
    try:
        if getattr(brief.preferences, "open_kitchen", False):
            target = {"living", "kitchen"}
            dropped = set()
            for w in list(getattr(plan, "walls", []) or []):
                ra = str(getattr(w, "room_a", "") or "")
                rb = str(getattr(w, "room_b", "") or "")
                ra_type = ra.split("_")[0].lower() if "_" in ra else ra.lower()
                rb_type = rb.split("_")[0].lower() if "_" in rb else rb.lower()
                if {ra_type, rb_type} == target:
                    wid = getattr(w, "wall_id", None)
                    if wid is not None:
                        dropped.add(wid)
            if dropped:
                plan.walls = [w for w in plan.walls
                              if getattr(w, "wall_id", None) not in dropped]
                plan.interior_walls = [w for w in getattr(plan, "interior_walls", [])
                                       if getattr(w, "wall_id", None) not in dropped]
                plan.doors = [d for d in getattr(plan, "doors", [])
                              if getattr(d, "wall_id", None) not in dropped]
                plan.windows = [w for w in getattr(plan, "windows", [])
                                if getattr(w, "wall_id", None) not in dropped]
                if getattr(plan, "metadata", None) is None:
                    plan.metadata = {}
                plan.metadata["open_kitchen_merged"] = sorted(dropped)
                plan.metadata["total_walls"] = len(plan.walls)
                plan.metadata["interior_walls"] = len(plan.interior_walls)
                plan.metadata["total_doors"] = len(plan.doors)
    except Exception:
        pass

    bd = score_breakdown(rooms, brief, rules, envelope=envelope)
    plan.metadata["candidate_score"] = score
    plan.metadata["layout_name"] = best_name
    plan.metadata["adjacency_targets"] = build_adjacency_targets(brief, rules)
    plan.metadata["plan_score"] = score_plan(plan, rules)
    plan.metadata["constraint_warnings"] = constraint_report.warnings
    plan.metadata["constraint_errors"] = constraint_report.errors
    plan.metadata["compliance"] = check_compliance(plan, rules).__dict__
    plan.metadata["score_breakdown"] = bd
    plan.metadata["plot_boundary"] = boundary

    try:
        from beld.validation.layout import validate_layout
        report = plan.metadata.setdefault("validation_report", {"issues": []})
        if isinstance(report, dict):
            report.setdefault("issues", [])
            report["issues"].extend(validate_layout(plan))
    except Exception:
        pass
    return plan

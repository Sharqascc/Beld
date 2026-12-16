from __future__ import annotations
from typing import List, Tuple

from shapely.geometry import Polygon

from beld.pipeline import FloorPlanPipeline
from .compute_envelope import compute_buildable_envelope
from .scorer import score_room_set, score_plan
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


def generate_layout_candidates(brief: LayoutBrief, rules: RuleProfile,
                               n: int = 4) -> List[Tuple[str, list, float]]:
    boundary = _boundary_for_brief(brief)
    envelope = compute_buildable_envelope(boundary, {
        "front": rules.plot.front_setback_m,
        "rear": rules.plot.rear_setback_m,
        "side": rules.plot.side_setback_m,
    })
    if envelope.is_empty:
        envelope = Polygon(boundary)

    counts = {r.type: r.count for r in brief.rooms}
    adjacency_targets = build_adjacency_targets(brief, rules)
    graph = build_spatial_graph(counts, adjacency_targets)

    # stash adjacency targets where scorer can read them
    try:
        brief.extra = dict(brief.extra or {})
        brief.extra["adjacency_targets"] = adjacency_targets
    except Exception:
        pass

    specs = [
        ("adjacency-horizontal",   dict(orientation="horizontal", use_adjacency=True)),
        ("adjacency-vertical",     dict(orientation="vertical",   use_adjacency=True)),
        ("brief-order-horizontal", dict(orientation="horizontal", use_adjacency=False)),
        ("brief-order-vertical",   dict(orientation="vertical",   use_adjacency=False)),
    ]

    candidates = []
    for name, kwargs in specs[:n]:
        rooms = allocate_rooms(envelope, brief, rules, **kwargs)
        s = score_room_set(rooms, brief, rules)
        if graph.edges:
            s += len(graph.edges) * 0.5
        candidates.append((name, rooms, s))

    candidates.sort(key=lambda x: x[2], reverse=True)
    return candidates


def generate_layout(brief: LayoutBrief, rules: RuleProfile):
    constraint_report = check_basic_constraints(brief, rules)
    candidates = generate_layout_candidates(brief, rules, n=4)
    if not candidates:
        raise ValueError("No candidate layouts generated")

    best_name, rooms, candidate_score = candidates[0]
    pipeline = FloorPlanPipeline(validate=True)
    pipeline.road_side = getattr(brief.site, "road_side", None) or "north"
    plan = pipeline.run(rooms)

    plan.metadata["candidate_score"] = candidate_score
    plan.metadata["layout_name"] = best_name
    plan.metadata["adjacency_targets"] = build_adjacency_targets(brief, rules)
    plan.metadata["plan_score"] = score_plan(plan, rules)
    plan.metadata["constraint_warnings"] = constraint_report.warnings
    plan.metadata["constraint_errors"] = constraint_report.errors
    plan.metadata["compliance"] = check_compliance(plan, rules).__dict__

    try:
        from beld.validation.layout import validate_layout
        report = plan.metadata.setdefault("validation_report", {"issues": []})
        if isinstance(report, dict):
            report.setdefault("issues", [])
            report["issues"].extend(validate_layout(plan))
    except Exception:
        pass

    return plan

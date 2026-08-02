from __future__ import annotations
from shapely.geometry import Polygon

from beld.pipeline import FloorPlanPipeline
from .compute_envelope import compute_buildable_envelope
from .candidate import make_horizontal_candidate, make_vertical_candidate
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

def generate_layout_candidates(brief: LayoutBrief, rules: RuleProfile, n: int = 4):
    boundary = _boundary_for_brief(brief)
    envelope = compute_buildable_envelope(boundary, {"front": rules.plot.front_setback_m, "rear": rules.plot.rear_setback_m, "side": rules.plot.side_setback_m})
    if envelope.is_empty:
        envelope = Polygon(boundary)
    counts = {r.type: r.count for r in brief.rooms}
    adjacency_targets = build_adjacency_targets(brief, rules)
    graph = build_spatial_graph(counts, adjacency_targets)
    candidates = []
    layouts = [
        ("front-biased-horizontal", allocate_rooms(envelope, brief, rules, orientation="horizontal")),
        ("front-biased-vertical", allocate_rooms(envelope, brief, rules, orientation="vertical")),
        ("horizontal", make_horizontal_candidate(envelope, counts)),
        ("vertical", make_vertical_candidate(envelope, counts)),
    ]
    for name, rooms in layouts[:n]:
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
    plan = FloorPlanPipeline(validate=True).run(rooms)
    plan.metadata["candidate_score"] = candidate_score
    plan.metadata["layout_name"] = best_name
    plan.metadata["adjacency_targets"] = build_adjacency_targets(brief, rules)
    plan.metadata["plan_score"] = score_plan(plan, rules)
    plan.metadata["constraint_warnings"] = constraint_report.warnings
    plan.metadata["constraint_errors"] = constraint_report.errors
    plan.metadata["compliance"] = check_compliance(plan, rules).__dict__
    return plan

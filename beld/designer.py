"""High-level design API: give a plot area, get ranked design options."""
from __future__ import annotations
from typing import Dict, List, Optional

from beld.brief.schema import LayoutBrief, SiteConstraints, RoomRequest, Preferences

_PROGRAM_BY_AREA = [
    (120, {"living": 1, "kitchen": 1, "bedroom": 1, "bathroom": 1}),
    (220, {"living": 1, "kitchen": 1, "bedroom": 2, "bathroom": 1}),
    (400, {"living": 1, "kitchen": 1, "bedroom": 2, "bathroom": 2}),
    (600, {"living": 1, "kitchen": 1, "bedroom": 3, "bathroom": 2}),
    (900, {"living": 1, "kitchen": 1, "bedroom": 3, "bathroom": 3, "dining": 1}),
]
_DEFAULT_LARGE = {"living": 1, "kitchen": 1, "bedroom": 4, "bathroom": 3, "dining": 1}


def suggest_program(plot_area_m2: float) -> Dict[str, int]:
    for limit, program in _PROGRAM_BY_AREA:
        if plot_area_m2 < limit:
            return dict(program)
    return dict(_DEFAULT_LARGE)


def design_from_area(plot_area_m2: float,
                     city: str = "Vadodara",
                     program: Optional[Dict[str, int]] = None,
                     preferences: Optional[Dict] = None,
                     road_side: str = "north",
                     max_options: int = 6,
                     jurisdiction: Optional[str] = None,
                     validate: bool = True) -> List:
    """Give a plot area, get back a list of ranked FloorPlans.

    Each plan's metadata contains:
      - layout_name      — which candidate config produced it
      - candidate_score  — 0-100 composite architectural score
      - score_breakdown  — per-dimension scores (geometry, daylight, ...)
      - validation_report.issues — layout-quality problems (may be empty)
    """
    from beld.rules.loader import load_rules
    from beld.planner.generator import (
        generate_layout_candidates, _boundary_for_brief, _envelope_for,
    )
    from beld.planner.scorer import score_breakdown
    from beld.pipeline import FloorPlanPipeline
    from beld.validation.layout import validate_layout

    if program is None:
        program = suggest_program(plot_area_m2)

    prefs_dict = dict(preferences or {})
    prefs_dict.setdefault("style", "modern")

    site = SiteConstraints(
        plot_area_m2=plot_area_m2, plot_boundary=None,
        road_side=road_side, city=city,
        authority=None, building_type="house", floors=1,
    )
    rooms_req = [RoomRequest(type=t, count=c) for t, c in program.items()]
    prefs = Preferences(**prefs_dict)
    brief = LayoutBrief(site=site, rooms=rooms_req, preferences=prefs,
                        notes="", raw_prompt="", extra={})

    rules = load_rules(jurisdiction=jurisdiction or city.lower())
    boundary = _boundary_for_brief(brief)
    envelope = _envelope_for(brief, rules, boundary)
    cands = generate_layout_candidates(brief, rules,
                                       n=max_options, plot_boundary=boundary)

    options = []
    for name, rooms, score in cands:
        try:
            pipeline = FloorPlanPipeline(validate=validate)
            pipeline.road_side = road_side
            plan = pipeline.run(rooms)
            issues = validate_layout(plan) if validate else []
            plan.metadata["validation_report"] = {"issues": issues}
            plan.metadata["layout_name"] = name
            plan.metadata["candidate_score"] = score
            plan.metadata["score_breakdown"] = score_breakdown(
                rooms, brief, rules, envelope=envelope)
            plan.metadata["plot_boundary"] = boundary
            options.append(plan)
        except Exception:
            continue
    return options

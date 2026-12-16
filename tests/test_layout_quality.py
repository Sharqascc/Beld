"""Architectural quality regression tests for the beld pipeline.

These tests run the demo prompt end-to-end and assert the plan satisfies
basic architectural sanity: no overlapping rooms, no duplicate polygons,
per-type sizing, corridor presence, reasonable aspect ratios.
"""
import pytest
from itertools import combinations

from shapely.ops import unary_union


@pytest.fixture(scope="module")
def plan():
    import runpy, sys
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(root))
    return runpy.run_path(str(root / "beld" / "brief_demo_v10.py"))["plan"]


@pytest.fixture(scope="module")
def room_map(plan):
    return {r.id: r for r in plan.rooms}


def test_no_room_overlap(plan):
    for a, b in combinations(plan.rooms, 2):
        inter = a.polygon.intersection(b.polygon).area
        assert inter < 1e-6, f"overlap {a.id} x {b.id}: {inter:.2f} m2"


def test_no_duplicate_polygons(plan):
    wkts = [r.polygon.wkt for r in plan.rooms]
    assert len(wkts) == len(set(wkts)), "duplicate room polygons present"


def test_union_equals_sum(plan):
    total = sum(r.polygon.area for r in plan.rooms)
    union = unary_union([r.polygon for r in plan.rooms]).area
    assert total == pytest.approx(union, abs=1e-6), (
        f"rooms double-count {total - union:.2f} m2"
    )


def test_bathroom_smaller_than_bedroom(plan):
    bath = max(r.area for r in plan.rooms if r.room_type == "bathroom")
    bed = min(r.area for r in plan.rooms if r.room_type == "bedroom")
    assert bath < bed, f"bathroom {bath:.1f} >= bedroom {bed:.1f}"


def test_parking_bay_size(plan):
    p = next(r for r in plan.rooms if r.room_type == "parking")
    assert 10.0 <= p.area <= 15.0, f"parking {p.area:.1f} m2 outside 10-15"


def test_rooms_have_reasonable_aspect(plan):
    for r in plan.rooms:
        if r.room_type == "corridor":
            continue
        x0, y0, x1, y1 = r.polygon.bounds
        w, h = x1 - x0, y1 - y0
        if min(w, h) > 0:
            aspect = max(w, h) / min(w, h)
            assert aspect <= 4.0, f"{r.id} aspect {aspect:.1f}:1"


def test_corridor_exists(plan):
    assert any(r.room_type == "corridor" for r in plan.rooms),         "no corridor in multi-room plan"


def test_validation_report_clean(plan):
    issues = plan.metadata.get("validation_report", {}).get("issues", [])
    assert issues == [], f"validation issues: {issues}"

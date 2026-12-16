"""Door topology regression tests: no forbidden pairs, capped openings,
parking has street gate, bathrooms single-door, etc."""
import pytest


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


@pytest.fixture(scope="module")
def interior_doors(plan):
    return [d for d in plan.doors if not d.is_exterior]


@pytest.fixture(scope="module")
def exterior_doors(plan):
    return [d for d in plan.doors if d.is_exterior]


FORBIDDEN_PAIRS = {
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


def test_no_forbidden_door_pairs(interior_doors, room_map):
    for d in interior_doors:
        ra = room_map.get(d.room_a)
        rb = room_map.get(d.room_b)
        if ra and rb:
            pair = frozenset({ra.room_type, rb.room_type})
            assert pair not in FORBIDDEN_PAIRS, (
                f"forbidden door {ra.room_type}->{rb.room_type} on {d.wall_id}"
            )


def test_bathroom_single_interior_door(interior_doors, room_map):
    counts = {}
    for d in interior_doors:
        for rid in (d.room_a, d.room_b):
            if rid:
                counts[rid] = counts.get(rid, 0) + 1
    for r in room_map.values():
        if r.room_type == "bathroom":
            n = counts.get(r.id, 0)
            assert n == 1, f"{r.id} has {n} interior doors (expected 1)"


def test_parking_single_interior_door(interior_doors, room_map):
    for r in room_map.values():
        if r.room_type == "parking":
            n = sum(1 for d in interior_doors if r.id in (d.room_a, d.room_b))
            assert n == 1, f"{r.id} has {n} interior doors (expected 1)"


def test_parking_has_street_gate(exterior_doors, room_map):
    parking = [r for r in room_map.values() if r.room_type == "parking"]
    if not parking:
        pytest.skip("no parking in plan")
    p = parking[0]
    gates = [d for d in exterior_doors
             if d.door_type == "vehicle_gate"
             and p.id in (d.room_a, d.room_b)]
    assert gates, "parking has no vehicle_gate on an exterior wall"
    widest = max(g.width for g in gates)
    assert widest >= 2.2, f"parking gate too narrow: {widest:.2f} m"


def test_parking_no_windows(plan):
    parking_ids = {r.id for r in plan.rooms if r.room_type == "parking"}
    for w in plan.windows:
        assert w.room not in parking_ids, (
            f"window on parking room {w.room} (should be gate only)"
        )


def test_front_door_exists(exterior_doors):
    assert any(d.door_type == "exterior_swing" for d in exterior_doors),         "no pedestrian exterior door"


def test_pedestrian_door_on_habitable_room(exterior_doors, room_map):
    habitable = {"living", "entry", "entrance", "foyer", "corridor"}
    ped = [d for d in exterior_doors if d.door_type == "exterior_swing"]
    assert ped, "no pedestrian front door"
    for d in ped:
        ra = room_map.get(d.room_a)
        rb = room_map.get(d.room_b)
        rt_a = ra.room_type if ra else None
        rt_b = rb.room_type if rb else None
        # exterior door should connect to a habitable room
        connected = {rt_a, rt_b}
        assert connected & habitable, (
            f"front door on non-habitable room: {connected}"
        )

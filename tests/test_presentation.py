from beld.presentation import furniture_for_room, estimate_cost, MATERIALS


class _Pt:
    def __init__(self, x, y):
        self.x = x
        self.y = y


class _Poly:
    def __init__(self, area, bounds):
        self.area = area
        self.bounds = bounds
        self.centroid = _Pt((bounds[0]+bounds[2])/2, (bounds[1]+bounds[3])/2)


class _Room:
    def __init__(self, room_type, area, bounds):
        self.room_type = room_type
        self.polygon = _Poly(area, bounds)
        self.centroid = ((bounds[0]+bounds[2])/2, (bounds[1]+bounds[3])/2)


def test_furniture_bedroom():
    r = _Room("bedroom", 10.5, (0, 0, 3.47, 3.03))
    items = furniture_for_room(r)
    assert len(items) == 1
    kind, x, y, w, d = items[0]
    assert kind == "bed"
    assert 0 <= x and x + w <= 3.47
    assert 0 <= y and y + d <= 3.03


def test_furniture_parking_has_car():
    r = _Room("parking", 12.5, (0, 0, 2.5, 5.0))
    items = furniture_for_room(r)
    assert any(k == "car" for k, *_ in items)


def test_furniture_kitchen_has_counter_and_island():
    r = _Room("kitchen", 7.5, (0, 0, 2.48, 3.03))
    kinds = [k for k, *_ in furniture_for_room(r)]
    assert "counter" in kinds
    assert "island" in kinds


def test_materials_nonempty():
    assert len(MATERIALS) >= 4
    assert all("name" in m and "color" in m for m in MATERIALS)


def test_estimate_cost_grows_with_area():
    plan_small = type("P", (), {"rooms": [_Room("bedroom", 10, (0, 0, 3, 3.33))]})()
    plan_large = type("P", (), {"rooms": [
        _Room("bedroom", 10, (0, 0, 3, 3.33)),
        _Room("living", 15, (4, 0, 8, 3.75)),
        _Room("kitchen", 7.5, (0, 4, 3, 6.5)),
    ]})()
    c1 = estimate_cost(plan_small)
    c2 = estimate_cost(plan_large)
    assert c2["total_inr"] > c1["total_inr"]
    assert c1["built_up_m2"] == 10.0

from beld.site import compute_setback_envelope, compute_gate_and_driveway, sun_path_points


def test_setback_envelope_rect():
    b = [(0, 0), (22.36, 0), (22.36, 22.36), (0, 22.36)]
    env = compute_setback_envelope(b, front=3.0, rear=3.0, side=1.5, road_side="north")
    xs = [p[0] for p in env]
    ys = [p[1] for p in env]
    assert abs(min(xs) - 1.5) < 1e-6
    assert abs(max(xs) - 20.86) < 1e-6
    assert abs(min(ys) - 3.0) < 1e-6
    assert abs(max(ys) - 19.36) < 1e-6


def test_sun_path_returns_points():
    pts = sun_path_points(22.3, 23.44, 3)
    assert len(pts) > 10
    high = [p for p in pts if p[2] > 85]
    assert len(high) > 0

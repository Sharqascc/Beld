from beld.environment import (
    sun_position_at_hour, sun_tick_points, room_wwr,
    room_ventilation_sides, vmc_height_m,
)


class _Pt:
    def __init__(self, x, y):
        self.x = x
        self.y = y


class _Ext:
    def __init__(self, length):
        self.length = length


class _Poly:
    def __init__(self, area, bounds, perimeter):
        self.area = area
        self.bounds = bounds
        self.centroid = _Pt((bounds[0]+bounds[2])/2, (bounds[1]+bounds[3])/2)
        self.exterior = _Ext(perimeter)


class _Room:
    def __init__(self, rid, rtype, area, bounds, perimeter):
        self.id = rid
        self.room_type = rtype
        self.polygon = _Poly(area, bounds, perimeter)


class _Window:
    def __init__(self, room, width, height, wall_angle=0.0):
        self.room = room
        self.width = width
        self.height = height
        self.wall_angle = wall_angle


def test_sun_position_noon_high():
    alt, az = sun_position_at_hour(22.3, 23.44, 12)
    assert alt > 80  # near zenith at summer solstice for 22.3N


def test_sun_tick_points_three_hours():
    pts = sun_tick_points(22.3, 23.44, (9, 12, 15))
    assert len(pts) == 3
    assert all(p[2] > 0 for p in pts)  # all above horizon at summer solstice


def test_room_wwr_basic():
    r = _Room("Living_1", "living", 15, (0, 0, 5, 3), 16)
    w = [_Window("Living_1", 1.5, 1.2, 0.0)]
    wwr, n = room_wwr(r, w, floor_height=3.0)
    assert n == 1
    assert abs(wwr - (1.5 * 1.2) / (16 * 3.0)) < 1e-6


def test_room_wwr_no_windows():
    r = _Room("Bedroom_1", "bedroom", 10, (0, 0, 3, 3.5), 13)
    wwr, n = room_wwr(r, [])
    assert wwr == 0.0
    assert n == 0


def test_ventilation_one_face_fails():
    r = _Room("Bedroom_1", "bedroom", 10, (0, 0, 3, 3.5), 13)
    w = [_Window("Bedroom_1", 1.2, 1.2, 0.0), _Window("Bedroom_1", 1.2, 1.2, 0.0)]
    assert room_ventilation_sides(r, w) == 1


def test_ventilation_two_faces_passes():
    r = _Room("Bedroom_1", "bedroom", 10, (0, 0, 3, 3.5), 13)
    w = [_Window("Bedroom_1", 1.2, 1.2, 0.0), _Window("Bedroom_1", 1.2, 1.2, 90.0)]
    assert room_ventilation_sides(r, w) == 2


def test_vmc_height_single_floor_ok():
    assert vmc_height_m(1) < 11.5


def test_vmc_height_three_floors_ok():
    assert vmc_height_m(3) < 11.5


def test_vmc_height_four_floors_fails():
    assert vmc_height_m(4) > 11.5

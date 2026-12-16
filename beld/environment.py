"""Environment helpers: sun hour position, per-room WWR + ventilation."""
import math


def sun_position_at_hour(lat_deg, dec_deg, hour):
    """(alt_deg, az_deg) at solar hour (12 = noon). hour 9 = morning, 15 = afternoon."""
    from beld.site import _sun_alt_az
    hour_angle = (hour - 12.0) * 15.0
    return _sun_alt_az(lat_deg, dec_deg, hour_angle)


def sun_tick_points(lat_deg=22.3, dec_deg=23.44, hours=(9, 12, 15)):
    """[(x_norm, y_norm, alt_deg, hour), ...] plan-view sun positions for given hours."""
    pts = []
    for h in hours:
        alt, az = sun_position_at_hour(lat_deg, dec_deg, h)
        if alt <= 0:
            continue
        r_norm = (90.0 - alt) / 90.0
        az_rad = math.radians(az)
        pts.append((r_norm * math.sin(az_rad), r_norm * math.cos(az_rad), alt, h))
    return pts


def _perimeter(poly):
    ext = getattr(poly, "exterior", None)
    if ext is not None:
        return ext.length
    b = poly.bounds
    return 2.0 * ((b[2] - b[0]) + (b[3] - b[1]))


def room_wwr(room, windows, floor_height=3.0, exterior_walls=None):
    """Window-to-wall ratio.

    When exterior_walls is provided: glazed_area / (exterior_wall_length *
    floor_height) — the NBC / ISO definition (building envelope only).
    Falls back to room perimeter * floor_height when exterior_walls is None.
    """
    poly = getattr(room, "polygon", None)
    if poly is None:
        return None, 0
    rid = getattr(room, "id", None)
    mine = [w for w in (windows or []) if getattr(w, "room", None) == rid]
    if not mine:
        return 0.0, 0
    glazed = sum((getattr(w, "width", 0) or 0) * (getattr(w, "height", 0) or 0)
                 for w in mine)
    if exterior_walls is not None:
        import math as _m
        ext_len = 0.0
        for w in exterior_walls:
            ra = getattr(w, "room_a", None)
            rb = getattr(w, "room_b", None)
            if ra != rid and rb != rid:
                continue
            length = getattr(w, "length", None)
            if length is None:
                x1 = getattr(w, "x1", None); y1 = getattr(w, "y1", None)
                x2 = getattr(w, "x2", None); y2 = getattr(w, "y2", None)
                if x1 is not None and x2 is not None and y1 is not None and y2 is not None:
                    length = _m.hypot(x2 - x1, y2 - y1)
                else:
                    length = 0.0
            ext_len += float(length or 0.0)
        wall = ext_len * floor_height
    else:
        wall = _perimeter(poly) * floor_height
    if wall <= 0:
        return None, len(mine)
    return glazed / wall, len(mine)


def room_ventilation_sides(room, windows):
    """Number of distinct wall orientations that carry a window (>=2 = cross-vent)."""
    rid = getattr(room, "id", None)
    angles = set()
    for w in (windows or []):
        if getattr(w, "room", None) == rid:
            a = getattr(w, "wall_angle", None)
            if a is not None:
                angles.add(round(float(a) % 180.0, 1))
    return len(angles)


def vmc_height_m(floors=1, floor_to_floor=3.2, plinth=0.5):
    return float(floors or 1) * floor_to_floor + plinth

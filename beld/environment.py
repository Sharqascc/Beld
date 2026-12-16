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


def room_wwr(room, windows, floor_height=3.0):
    """Window-to-wall ratio for one room: glazed area / (perimeter * floor_height)."""
    poly = getattr(room, "polygon", None)
    if poly is None:
        return None, 0
    rid = getattr(room, "id", None)
    mine = [w for w in (windows or []) if getattr(w, "room", None) == rid]
    if not mine:
        return 0.0, 0
    glazed = sum((getattr(w, "width", 0) or 0) * (getattr(w, "height", 0) or 0)
                 for w in mine)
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

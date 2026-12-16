"""Site analysis helpers: setback envelope, gate/driveway, sun path."""
import math


def compute_setback_envelope(boundary, front=3.0, rear=3.0, side=1.5, road_side="north"):
    """Return inner setback-envelope polygon for the plot boundary.

    For axis-aligned rectangular plots: asymmetric inset per road_side.
    Otherwise falls back to a uniform inset by min(front, rear, side).
    """
    if not boundary or len(boundary) < 3:
        return None
    xs = [p[0] for p in boundary]
    ys = [p[1] for p in boundary]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    dx = sorted(set(round(x, 3) for x in xs))
    dy = sorted(set(round(y, 3) for y in ys))
    if len(dx) == 2 and len(dy) == 2:
        if road_side == "north":
            return [(minx + side, miny + rear), (maxx - side, miny + rear),
                    (maxx - side, maxy - front), (minx + side, maxy - front)]
        if road_side == "south":
            return [(minx + side, miny + front), (maxx - side, miny + front),
                    (maxx - side, maxy - rear), (minx + side, maxy - rear)]
        if road_side == "east":
            return [(minx + rear, miny + side), (maxx - front, miny + side),
                    (maxx - front, maxy - side), (minx + rear, maxy - side)]
        if road_side == "west":
            return [(minx + front, miny + side), (maxx - rear, miny + side),
                    (maxx - rear, maxy - side), (minx + front, maxy - side)]
    s = min(front, rear, side)
    return [(minx + s, miny + s), (maxx - s, miny + s),
            (maxx - s, maxy - s), (minx + s, maxy - s)]


def compute_gate_and_driveway(boundary, rooms, road_side="north", gate_width=2.5):
    if not boundary or len(boundary) < 3:
        return None
    xs = [p[0] for p in boundary]
    ys = [p[1] for p in boundary]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)

    parking = None
    for r in rooms:
        rt = (getattr(r, "room_type", "") or "").lower()
        if rt == "parking":
            parking = r
            break
    if not parking:
        return None
    pcx, pcy = _centroid_xy(parking)
    pb = parking.polygon.bounds  # (minx, miny, maxx, maxy)

    if road_side == "north":
        gy = maxy
        gx = max(minx + 1.5 + gate_width / 2, min(pcx, maxx - 1.5 - gate_width / 2))
        gate_a = (gx - gate_width / 2, gy)
        gate_b = (gx + gate_width / 2, gy)
        drive = [(gx, gy), (gx, pb[3])]
    elif road_side == "south":
        gy = miny
        gx = max(minx + 1.5 + gate_width / 2, min(pcx, maxx - 1.5 - gate_width / 2))
        gate_a = (gx - gate_width / 2, gy)
        gate_b = (gx + gate_width / 2, gy)
        drive = [(gx, gy), (gx, pb[1])]
    elif road_side == "east":
        gx = maxx
        gy = max(miny + 1.5 + gate_width / 2, min(pcy, maxy - 1.5 - gate_width / 2))
        gate_a = (gx, gy - gate_width / 2)
        gate_b = (gx, gy + gate_width / 2)
        drive = [(gx, gy), (pb[2], gy)]
    elif road_side == "west":
        gx = minx
        gy = max(miny + 1.5 + gate_width / 2, min(pcy, maxy - 1.5 - gate_width / 2))
        gate_a = (gx, gy - gate_width / 2)
        gate_b = (gx, gy + gate_width / 2)
        drive = [(gx, gy), (pb[0], gy)]
    else:
        return None

    return {
        "gate_a": gate_a, "gate_b": gate_b,
        "gate_center": ((gate_a[0] + gate_b[0]) / 2, (gate_a[1] + gate_b[1]) / 2),
        "driveway_path": drive, "gate_width_m": gate_width, "road_side": road_side,
    }


def _sun_alt_az(lat_deg, dec_deg, hour_angle_deg):
    lat = math.radians(lat_deg)
    dec = math.radians(dec_deg)
    H = math.radians(hour_angle_deg)
    sin_alt = math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(H)
    sin_alt = max(-1.0, min(1.0, sin_alt))
    alt = math.asin(sin_alt)
    cos_alt = math.cos(alt)
    if cos_alt < 1e-9:
        return math.degrees(alt), 0.0
    cos_A = (math.sin(dec) - math.sin(alt) * math.sin(lat)) / (cos_alt * math.cos(lat))
    cos_A = max(-1.0, min(1.0, cos_A))
    A = math.acos(cos_A)
    if hour_angle_deg > 0:
        A = 2 * math.pi - A
    return math.degrees(alt), math.degrees(A)


def sun_path_points(latitude_deg=22.3, declination_deg=23.44, step_deg=3):
    """(x_norm, y_norm, alt_deg) points for a sun path; +y is north; radius=1 at horizon."""
    lat = math.radians(latitude_deg)
    dec = math.radians(declination_deg)
    try:
        H0 = math.degrees(math.acos(max(-1.0, min(1.0, -math.tan(lat) * math.tan(dec)))))
    except Exception:
        return []
    pts = []
    h = -int(H0)
    while h <= int(H0):
        alt, az = _sun_alt_az(latitude_deg, declination_deg, h)
        if alt > 0:
            r_norm = (90.0 - alt) / 90.0
            az_rad = math.radians(az)
            pts.append((r_norm * math.sin(az_rad), r_norm * math.cos(az_rad), alt))
        h += step_deg
    return pts

def _centroid_xy(room):
    """Return (x, y) from Room.centroid (tuple) or polygon.centroid (Point)."""
    c = getattr(room, "centroid", None)
    if c is not None:
        if hasattr(c, "x") and hasattr(c, "y"):
            return c.x, c.y
        if isinstance(c, (tuple, list)) and len(c) >= 2:
            return c[0], c[1]
    poly = getattr(room, "polygon", None)
    if poly is not None:
        c2 = poly.centroid
        return c2.x, c2.y
    return 0.0, 0.0

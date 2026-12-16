"""Drawing helpers for the architect's sheet."""
from datetime import datetime


def room_label(room):
    """Return (title_text, area_text) for a room label."""
    rt = (getattr(room, "room_type", "") or "room").upper()
    poly = getattr(room, "polygon", None)
    area = poly.area if poly else 0.0
    return rt, f"{area:.1f} m²"


def unique_x_edges(rooms):
    """Sorted unique room-edge x-coordinates (for horizontal dimension chain)."""
    xs = set()
    for r in rooms:
        poly = getattr(r, "polygon", None)
        if poly is None:
            continue
        b = poly.bounds
        xs.add(round(b[0], 2))
        xs.add(round(b[2], 2))
    return sorted(xs)


def unique_y_edges(rooms):
    """Sorted unique room-edge y-coordinates (for vertical dimension chain)."""
    ys = set()
    for r in rooms:
        poly = getattr(r, "polygon", None)
        if poly is None:
            continue
        b = poly.bounds
        ys.add(round(b[1], 2))
        ys.add(round(b[3], 2))
    return sorted(ys)


def scale_bar_segments(total_m=6, segment_m=1):
    """Return list of (start_m, end_m) for a scale bar in metres."""
    segs = []
    n = int(total_m / segment_m)
    for i in range(n):
        segs.append((i * segment_m, (i + 1) * segment_m))
    return segs


TITLE_BLOCK = {
    "project": "RESIDENTIAL DESIGN — 2 BEDROOM HOUSE",
    "plot": "500 m² plot · Vadodara",
    "sheet": "A-001",
    "disclaimer": "NOT FOR CONSTRUCTION",
    "author": "Beld",
}


LEGEND_ITEMS = [
    ("boundary", "Plot boundary"),
    ("setback", "Setback line"),
    ("sunpath", "Sun path (summer/winter)"),
    ("gate", "Gate"),
    ("driveway", "Driveway"),
    ("furniture", "Furniture"),
]


def title_block_date():
    return datetime.now().strftime("%Y-%m-%d")

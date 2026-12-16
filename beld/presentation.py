"""Furniture, materials, and cost estimation for a FloorPlan."""
from datetime import datetime


def furniture_for_room(room):
    """Return [(kind, x, y, w, d), ...] furniture primitives in world coords.

    Uses the room polygon's bounding box + room_type. Primitives are
    placed inside the room, oriented along the longer dimension.
    """
    rt = (getattr(room, "room_type", "") or "").lower()
    poly = getattr(room, "polygon", None)
    if poly is None:
        return []
    minx, miny, maxx, maxy = poly.bounds
    w, d = maxx - minx, maxy - miny
    if w <= 0 or d <= 0:
        return []
    items = []
    horizontal = w >= d

    if rt == "bedroom":
        if horizontal:
            bw, bd = min(2.0, w * 0.65), min(1.5, d * 0.55)
            items.append(("bed", minx + 0.15, (miny + maxy) / 2 - bd / 2, bw, bd))
        else:
            bw, bd = min(1.5, w * 0.55), min(2.0, d * 0.65)
            items.append(("bed", (minx + maxx) / 2 - bw / 2, miny + 0.15, bw, bd))

    elif rt == "living":
        if horizontal:
            sw, sd = min(3.0, w * 0.6), min(0.9, d * 0.3)
            items.append(("sofa", minx + 0.15, miny + 0.15, sw, sd))
            tw, td = min(1.2, w * 0.25), min(0.6, d * 0.2)
            items.append(("table", minx + 0.15 + sw * 0.4, miny + 0.15 + sd + 0.3, tw, td))
        else:
            sw, sd = min(0.9, w * 0.3), min(3.0, d * 0.6)
            items.append(("sofa", minx + 0.15, miny + 0.15, sw, sd))
            tw, td = min(0.6, w * 0.2), min(1.2, d * 0.25)
            items.append(("table", minx + 0.15 + sw + 0.3, miny + 0.15 + sd * 0.4, tw, td))

    elif rt == "kitchen":
        if horizontal:
            cw, cd = w - 0.3, min(0.6, d * 0.25)
            items.append(("counter", minx + 0.15, miny + 0.15, cw, cd))
            iw, id_ = min(1.6, w * 0.35), min(0.8, d * 0.3)
            items.append(("island", (minx + maxx) / 2 - iw / 2, (miny + maxy) / 2 - id_ / 2, iw, id_))
        else:
            cw, cd = min(0.6, w * 0.25), d - 0.3
            items.append(("counter", minx + 0.15, miny + 0.15, cw, cd))
            iw, id_ = min(0.8, w * 0.3), min(1.6, d * 0.35)
            items.append(("island", (minx + maxx) / 2 - iw / 2, (miny + maxy) / 2 - id_ / 2, iw, id_))

    elif rt == "bathroom":
        items.append(("wc", minx + 0.15, miny + 0.15, 0.5, 0.4))
        items.append(("basin", maxx - 0.65, maxy - 0.55, 0.5, 0.4))
        items.append(("shower", minx + 0.15, maxy - 0.8, 0.8, 0.65))

    elif rt == "parking":
        if horizontal:
            cw, cd = min(4.5, w * 0.85), min(1.8, d * 0.7)
        else:
            cw, cd = min(1.8, w * 0.7), min(4.5, d * 0.85)
        items.append(("car", (minx + maxx) / 2 - cw / 2, (miny + maxy) / 2 - cd / 2, cw, cd))

    elif rt == "dining":
        tw, td = min(1.4, w * 0.5), min(0.9, d * 0.4)
        items.append(("dining_table", (minx + maxx) / 2 - tw / 2, (miny + maxy) / 2 - td / 2, tw, td))

    return items


MATERIALS = [
    {"name": "Exposed concrete", "color": "#b8b8b8", "use": "Structure, slabs"},
    {"name": "Glass",            "color": "#a8c8e0", "use": "Windows, railings"},
    {"name": "Wood slats",       "color": "#c8a878", "use": "Feature walls, ceiling"},
    {"name": "Steel",            "color": "#4a4a4a", "use": "Frames, staircase"},
]


def estimate_cost(plan, rate_per_sqft=2000.0):
    """Vadodara residential cost estimate from built-up area."""
    rooms = list(getattr(plan, "rooms", []) or [])
    built_m2 = sum(
        (r.polygon.area if getattr(r, "polygon", None) else 0.0) for r in rooms
    )
    built_sqft = built_m2 * 10.764
    total = built_sqft * rate_per_sqft
    breakdown = {
        "structure":   round(total * 0.45, 0),
        "finishes":    round(total * 0.30, 0),
        "mep":         round(total * 0.15, 0),
        "contingency": round(total * 0.10, 0),
    }
    per_room = []
    for r in rooms:
        poly = getattr(r, "polygon", None)
        if poly is None:
            continue
        nm = getattr(r, "room_type", "room")
        a = poly.area
        per_room.append({
            "name": nm,
            "area_m2": round(a, 2),
            "cost_inr": round(a * 10.764 * rate_per_sqft, 0),
        })
    return {
        "built_up_m2": round(built_m2, 2),
        "built_up_sqft": round(built_sqft, 1),
        "rate_per_sqft": rate_per_sqft,
        "total_inr": round(total, 0),
        "breakdown": breakdown,
        "per_room": per_room,
        "currency": "INR",
    }

def attach_cost(plan):
    if getattr(plan, "metadata", None) is None:
        plan.metadata = {}
    plan.metadata["cost_estimate"] = estimate_cost(plan)
    return plan.metadata["cost_estimate"]

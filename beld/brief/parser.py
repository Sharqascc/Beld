from __future__ import annotations
import re
from .schema import LayoutBrief, RoomRequest, Preferences, SiteConstraints

ROOM_PATTERNS = {
    "bedroom": re.compile(r"(?<!\w)(\d+)\s*(?:bedroom|bed rooms?|bhk)\b", re.I),
    "living": re.compile(r"(?<!\w)(\d+)\s*(?:living|hall|living room)\b", re.I),
    "kitchen": re.compile(r"(?<!\w)(\d+)\s*(?:kitchen)\b", re.I),
    "bathroom": re.compile(r"(?<!\w)(\d+)\s*(?:bathroom|toilet|wc|washroom)\b", re.I),
    "parking": re.compile(r"(?<!\w)(\d+)\s*(?:car parking|parking slots?|parking)\b", re.I),
}

AREA_PATTERNS = [
    re.compile(r"(\d+(?:\.\d+)?)\s*m2\b", re.I),
    re.compile(r"(\d+(?:\.\d+)?)\s*sqm\b", re.I),
    re.compile(r"(\d+(?:\.\d+)?)\s*sq\s*ft\b", re.I),
]

CITY_PATTERNS = [
    re.compile(r"\bin\s+([A-Za-z][A-Za-z\s\.-]{1,40}?)(?=\s+(?:with|for|and|,|\.|$))", re.I),
    re.compile(r"\bat\s+([A-Za-z][A-Za-z\s\.-]{1,40}?)(?=\s+(?:with|for|and|,|\.|$))", re.I),
]

def _find_float(patterns, text: str, default: float = 0.0) -> float:
    for pat in patterns:
        m = pat.search(text)
        if m:
            return float(m.group(1))
    return default

def _find_int(pattern: re.Pattern, text: str, default: int = 0) -> int:
    m = pattern.search(text)
    return int(m.group(1)) if m else default

def _parse_room_counts(text: str):
    counts = {}
    for room_type, pat in ROOM_PATTERNS.items():
        n = _find_int(pat, text, 0)
        if room_type != "parking" and n:
            counts[room_type] = n
    if not counts:
        bhk = re.search(r"(\d+)\s*bhk\b", text, flags=re.I)
        if bhk:
            counts["bedroom"] = int(bhk.group(1))
    return counts

def _infer_standard_support_rooms(text: str, counts: dict) -> dict:
    if any(k in text for k in ("house", "home", "apartment", "flat")):
        counts.setdefault("living", 1)
        counts.setdefault("kitchen", 1)
        bedroom_count = counts.get("bedroom", 0)
        counts.setdefault("bathroom", max(1, bedroom_count))
    if "2 bhk" in text or "2bhk" in text or counts.get("bedroom", 0) == 2:
        counts.setdefault("living", 1)
        counts.setdefault("kitchen", 1)
        counts.setdefault("bathroom", 2)
    return counts

def parse_prompt(prompt: str) -> LayoutBrief:
    text = prompt.strip()
    lower = text.lower()
    plot_area = _find_float(AREA_PATTERNS, lower, 0.0)

    room_counts = _infer_standard_support_rooms(lower, _parse_room_counts(lower))
    rooms = [RoomRequest(type=t, count=c) for t, c in room_counts.items()]
    if not rooms:
        rooms = [
            RoomRequest(type="living", count=1),
            RoomRequest(type="bedroom", count=2),
            RoomRequest(type="kitchen", count=1),
            RoomRequest(type="bathroom", count=2),
        ]

    parking_slots = _find_int(ROOM_PATTERNS["parking"], lower, 0)
    prefs = Preferences(
        open_kitchen=bool(re.search(r"\bopen\s+kitchen\b|\bopen\s+plan\b", lower)),
        natural_light=not bool(re.search(r"\bno\s+natural\s+light\b", lower)),
        vastu=bool(re.search(r"\bvastu\b", lower)),
        parking_slots=parking_slots,
        style=("modern" if "modern" in lower else "traditional" if "traditional" in lower else "modern"),
    )

    city = None
    for pat in CITY_PATTERNS:
        m = pat.search(text)
        if m:
            city = re.sub(r"\s+", " ", m.group(1)).strip().rstrip('.,')
            break

    site = SiteConstraints(plot_area_m2=float(plot_area or 0.0), city=city, building_type="house", floors=1)
    return LayoutBrief(site=site, rooms=rooms, preferences=prefs, raw_prompt=prompt)

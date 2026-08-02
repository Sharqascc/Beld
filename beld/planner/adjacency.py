from __future__ import annotations
from typing import Dict, List, Tuple

from beld.brief.schema import LayoutBrief
from beld.rules.schema import RuleProfile

def build_adjacency_targets(brief: LayoutBrief, rules: RuleProfile) -> List[Tuple[str, str]]:
    req = {r.type: r.count for r in brief.rooms}
    targets: List[Tuple[str, str]] = []
    if req.get("bedroom", 0) and req.get("bathroom", 0):
        targets.append(("bedroom", "bathroom"))
    if req.get("living", 0) and req.get("kitchen", 0):
        targets.append(("living", "kitchen"))
    if req.get("living", 0) and req.get("bedroom", 0):
        targets.append(("living", "bedroom"))
    if brief.preferences.open_kitchen:
        targets.append(("living", "kitchen"))
    dedup = []
    seen = set()
    for a, b in targets:
        key = tuple(sorted((a, b)))
        if key not in seen:
            seen.add(key)
            dedup.append((a, b))
    return dedup

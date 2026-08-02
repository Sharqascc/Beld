from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

@dataclass
class RoomNode:
    room_type: str
    count: int = 1
    attrs: Dict[str, object] = field(default_factory=dict)

@dataclass
class SpatialGraph:
    nodes: List[RoomNode]
    edges: List[Tuple[str, str, int]] = field(default_factory=list)

def build_spatial_graph(room_counts: Dict[str, int], adjacency_targets: List[Tuple[str, str]]) -> SpatialGraph:
    nodes = [RoomNode(room_type=t, count=c) for t, c in room_counts.items()]
    edges = []
    for a, b in adjacency_targets:
        edges.append((a, b, 1))
    return SpatialGraph(nodes=nodes, edges=edges)

def graph_order(room_counts: Dict[str, int], adjacency_targets: List[Tuple[str, str]]) -> List[str]:
    priority = []
    seen = set()
    def add(rt):
        if rt in room_counts and room_counts[rt] > 0 and rt not in seen:
            seen.add(rt)
            priority.append(rt)
    add("living")
    add("kitchen")
    add("bathroom")
    for a, b in adjacency_targets:
        add(a)
        add(b)
    for rt in room_counts:
        add(rt)
    return priority

from __future__ import annotations
from pathlib import Path

def _seg_endpoints(seg):
    if all(hasattr(seg, a) for a in ("x1", "y1", "x2", "y2")):
        return _seg_endpoints(seg)[0], _seg_endpoints(seg)[1], _seg_endpoints(seg)[2], _seg_endpoints(seg)[3]
    if hasattr(seg, "line") and hasattr(seg.line, "coords"):
        c = list(seg.line.coords)
        return c[0][0], c[0][1], c[-1][0], c[-1][1]
    raise AttributeError("Unsupported wall segment shape")

from typing import Optional, Union

from beld.models import FloorPlan
from beld.rendering import SVGRenderer


def export_svg(
    plan: FloorPlan,
    path: Union[str, Path],
    renderer: Optional[SVGRenderer] = None,
) -> None:
    """Render plan to SVG file. Uses default SVGRenderer if none supplied."""
    r = renderer or SVGRenderer()
    Path(path).write_text(r.render(plan), encoding="utf-8")

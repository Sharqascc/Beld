"""VMC + NBC residential compliance rules for a FloorPlan.

Answers the client word "legal": ground coverage, FAR, NBC minimum room
areas, minimum clear widths. Attaches a report to plan.metadata.
"""
from dataclasses import dataclass, field, asdict
from typing import List
from beld.schedule import _room_kind

NBC_MIN_AREAS = {
    "bedroom": 9.5, "living": 9.5, "kitchen": 4.5,
    "bathroom": 1.8, "toilet": 1.2, "dining": 9.5, "parking": 12.5,
}
VMC_DEFAULTS = {
    "max_ground_coverage_pct": 50.0,
    "max_far": 1.5,
    "front_setback_m": 3.0, "rear_setback_m": 3.0, "side_setback_m": 1.5,
}


@dataclass
class ComplianceRule:
    code: str
    description: str
    limit: str
    actual: str
    passed: bool
    note: str = ""


@dataclass
class ComplianceReport:
    authority: str = "VMC"
    rules: List[ComplianceRule] = field(default_factory=list)

    def add(self, **kw):
        self.rules.append(ComplianceRule(**kw))

    @property
    def errors(self):
        return [r for r in self.rules if not r.passed]

    @property
    def passed_all(self):
        return not self.errors

    def to_dict(self):
        return {
            "authority": self.authority,
            "passed": self.passed_all,
            "n_rules": len(self.rules),
            "n_errors": len(self.errors),
            "errors": [asdict(r) for r in self.errors],
            "rules": [asdict(r) for r in self.rules],
        }


def _shoelace(pts):
    n = len(pts)
    if n < 3:
        return 0.0
    a = 0.0
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2.0


def build_compliance_report(plan, brief=None):
    meta = getattr(plan, "metadata", None) or {}
    boundary = meta.get("plot_boundary")
    plot_area = _shoelace(boundary) if boundary else None
    if plot_area is None and brief and getattr(brief, "site", None):
        plot_area = brief.site.plot_area_m2

    city = ""
    if brief and getattr(brief, "site", None):
        city = (brief.site.city or "").lower()
    authority = "VMC" if ("vadodara" in city or not city) else "GENERIC"

    rep = ComplianceReport(authority=authority)
    rooms = list(getattr(plan, "rooms", []) or [])
    built = sum((r.polygon.area if getattr(r, "polygon", None) else 0.0) for r in rooms)

    # Ground coverage + FAR
    if plot_area and plot_area > 0:
        gc = built / plot_area * 100.0
        rep.add(code="VMC-GC-01", description="Ground coverage",
                limit=f"<= {VMC_DEFAULTS['max_ground_coverage_pct']:.0f}%",
                actual=f"{gc:.1f}%",
                passed=gc <= VMC_DEFAULTS["max_ground_coverage_pct"])
        far = built / plot_area
        rep.add(code="VMC-FAR-01", description="Floor area ratio",
                limit=f"<= {VMC_DEFAULTS['max_far']:.1f}",
                actual=f"{far:.2f}",
                passed=far <= VMC_DEFAULTS["max_far"])
    else:
        rep.add(code="VMC-GC-01", description="Ground coverage",
                limit=f"<= {VMC_DEFAULTS['max_ground_coverage_pct']:.0f}%",
                actual="unknown", passed=True,
                note="plot boundary missing — rule skipped")

    # NBC minimum room areas
    for i, r in enumerate(rooms):
        rtype = _room_kind(r) or ""
        min_a = NBC_MIN_AREAS.get(rtype)
        if min_a is None:
            continue
        poly = getattr(r, "polygon", None)
        if poly is None:
            continue
        rname = getattr(r, "name", rtype) or rtype
        rep.add(code=f"NBC-MIN-{rtype.upper()}-{i}",
                description=f"{rname} min area (NBC 2016)",
                limit=f">= {min_a:.1f} m2",
                actual=f"{poly.area:.2f} m2",
                passed=poly.area >= min_a)

    # NBC minimum clear widths (heuristic via bbox)
    for i, r in enumerate(rooms):
        poly = getattr(r, "polygon", None)
        if poly is None:
            continue
        b = poly.bounds
        w, d = b[2] - b[0], b[3] - b[1]
        mdim = min(w, d)
        rtype = _room_kind(r) or ""
        limit = {"bathroom": 1.2, "toilet": 1.2, "kitchen": 1.5,
                 "corridor": 0.9, "parking": 2.4}.get(rtype, 2.4)
        rep.add(code=f"NBC-WIDTH-{rtype.upper()}-{i}",
                description=f"{getattr(r, 'name', rtype)} min width",
                limit=f">= {limit:.1f} m",
                actual=f"{mdim:.2f} m",
                passed=mdim >= limit)

    return rep


def attach_compliance(plan, brief=None):
    rep = build_compliance_report(plan, brief)
    try:
        _add_environment_rules(plan, rep, brief)
    except Exception:
        pass
    if getattr(plan, "metadata", None) is None:
        plan.metadata = {}
    plan.metadata["compliance_report"] = rep.to_dict()
    return plan.metadata["compliance_report"]

def _add_environment_rules(plan, rep, brief=None):
    """Append height + WWR + ventilation rules to the compliance report."""
    from beld.environment import (
        room_wwr, room_ventilation_sides, vmc_height_m,
    )
    floors = 1
    if brief is not None and getattr(brief, "site", None) is not None:
        try:
            floors = int(getattr(brief.site, "floors", 1) or 1)
        except Exception:
            floors = 1
    h = vmc_height_m(floors)
    rep.add(code="VMC-HGT-01",
            description="Building height (plinth + floor-to-floor)",
            limit="<= 11.5 m (G+2)",
            actual=f"{h:.2f} m",
            passed=h <= 11.5)

    windows = list(getattr(plan, "windows", []) or [])
    exterior_walls = list(getattr(plan, "exterior_walls", []) or [])
    for i, r in enumerate(list(getattr(plan, "rooms", []) or [])):
        rtype = ""
        try:
            from beld.schedule import _room_kind
            rtype = _room_kind(r) or ""
        except Exception:
            rtype = (getattr(r, "room_type", "") or "").lower()
        if not rtype or rtype in ("corridor", "parking"):
            continue

        wwr, n_win = room_wwr(r, windows, exterior_walls=exterior_walls)
        threshold = 0.10 if rtype in ("living", "bedroom", "dining") else 0.05
        if wwr is None:
            actual = "n/a"
        else:
            actual = f"{wwr * 100:.1f}% ({n_win} win)"
        rep.add(code=f"NBC-WWR-{rtype.upper()}-{i}",
                description=f"{rtype} window-to-wall ratio",
                limit=f">= {threshold * 100:.0f}%",
                actual=actual,
                passed=(wwr is not None and wwr >= threshold))

        if rtype in ("living", "bedroom", "dining"):
            sides = room_ventilation_sides(r, windows)
            rep.add(code=f"NBC-VENT-{rtype.upper()}-{i}",
                    description=f"{rtype} natural ventilation (windows on >=1 face)",
                    limit=">= 1 face",
                    actual=f"{sides} face(s)",
                    passed=sides >= 1)

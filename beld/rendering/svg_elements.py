from __future__ import annotations
import math

from beld.models import Door, Room, WallSegment, Window


class SVGElementMixin:
    def _render_style(self) -> str:
        return (
            "<style>"
            ".room{fill:#fafafa;stroke:#666;stroke-width:1.2;}"
            ".label{font-family:'Helvetica Neue',Arial,sans-serif;font-size:11px;font-weight:600;text-anchor:middle;fill:#222;}"
            ".label-sub{font-size:9px;font-weight:400;fill:#666;}"
            ".door{stroke:#222;stroke-width:1.6;fill:none;}"
            ".door-arc{stroke:#666;stroke-width:1;fill:none;stroke-dasharray:3,2;}"
            ".ext-door{stroke:#111;stroke-width:2;fill:none;}"
            ".window{fill:#ffffff;fill-opacity:1;stroke:#222;stroke-width:1.4;}"
            ".plot-boundary{fill:none;stroke:#666;stroke-width:1.6;stroke-dasharray:8,5;stroke-linejoin:round;}"
            ".plot-boundary-label{font-family:'Helvetica Neue',Arial,sans-serif;font-size:11px;font-weight:600;fill:#444;font-style:italic;}"
            ".compass-ring{fill:#ffffff;fill-opacity:0.92;stroke:#222;stroke-width:1.4;}"
            ".compass-north{fill:#222;stroke:#222;stroke-width:0.5;stroke-linejoin:round;}"
            ".compass-south{fill:#ffffff;stroke:#222;stroke-width:1.0;stroke-linejoin:round;}"
            ".compass-label{font-family:'Helvetica Neue',Arial,sans-serif;font-size:11px;font-weight:700;fill:#222;}"
            ".dim-line{stroke:#666;stroke-width:0.7;stroke-opacity:0.8;}"
            ".dim-text{font-family:'Helvetica Neue',Arial,sans-serif;font-size:8px;fill:#444;}"
            ".dim-text.plot-edge{font-size:10px;font-weight:700;fill:#333;}"
            ".panel-bg{fill:#fafafa;stroke:#ddd;stroke-width:0.5;}"
            ".panel-title{font-family:'Helvetica Neue',Arial,sans-serif;font-size:11px;font-weight:700;fill:#222;}"
            ".panel-head{font-family:'Helvetica Neue',Arial,sans-serif;font-size:9px;font-weight:700;fill:#333;}"
            ".panel-text{font-family:'Helvetica Neue',Arial,sans-serif;font-size:9px;fill:#444;}"
            ".panel-err{font-family:'Helvetica Neue',Arial,sans-serif;font-size:9px;fill:#c00;font-weight:600;}"
            ".panel-ok{font-family:'Helvetica Neue',Arial,sans-serif;font-size:9px;fill:#070;font-weight:600;}"
            "</style>"
        )

    def _render_room(self, room: Room) -> str:
        pts = " ".join(self._pt(x, y) for x, y in room.polygon.exterior.coords[:-1])
        c = room.polygon.centroid
        cx, cy = self._to_svg(c.x, c.y)
        lines = [
            f'<polygon class="room" points="{pts}"/>',
            f'<text class="label" x="{cx:.2f}" y="{cy:.2f}" dy="-4">',
            f'<tspan>{room.id}</tspan>',
            f'<tspan class="label-sub" x="{cx:.2f}" dy="14">({room.room_type})</tspan>',
            "</text>",
        ]
        return "".join(lines)

    def _render_wall(self, wall: WallSegment) -> str:
        colour = self.EXTERIOR_WALL_COLOUR if wall.exterior else self.INTERIOR_WALL_COLOUR
        sw = 3.5 if wall.exterior else 2.5
        gaps = getattr(self, "_wall_gaps", {}).get(wall.wall_id, [])

        spans = []
        cursor = 0.0
        for a, b in gaps:
            if a > cursor:
                spans.append((cursor, a))
            cursor = max(cursor, b)
        if cursor < 1.0:
            spans.append((cursor, 1.0))
        if not gaps:
            spans = [(0.0, 1.0)]

        lines = []
        for t0, t1 in spans:
            if t1 - t0 <= 1e-6:
                continue
            x1 = wall.x1 + (wall.x2 - wall.x1) * t0
            y1 = wall.y1 + (wall.y2 - wall.y1) * t0
            x2 = wall.x1 + (wall.x2 - wall.x1) * t1
            y2 = wall.y1 + (wall.y2 - wall.y1) * t1
            sx1, sy1 = self._to_svg(x1, y1)
            sx2, sy2 = self._to_svg(x2, y2)
            lines.append(
                f'<line x1="{sx1:.2f}" y1="{sy1:.2f}" x2="{sx2:.2f}" y2="{sy2:.2f}" '
                f'stroke="{colour}" stroke-width="{sw}" stroke-linecap="butt"/>'
            )
        return "".join(lines)

    def _render_window(self, win: Window) -> str:
        cx, cy = self._to_svg(win.center[0], win.center[1])
        half = (win.width * self.scale) / 2
        a = math.radians(win.wall_angle)
        cos_a, sin_a = math.cos(a), math.sin(a)

        corners = [(-half, -4), (half, -4), (half, 4), (-half, 4)]
        pts = " ".join(
            f"{cx + dx*cos_a - dy*sin_a:.2f},{cy + dx*sin_a + dy*cos_a:.2f}"
            for dx, dy in corners
        )

        lx1 = cx - half * cos_a
        ly1 = cy - half * sin_a
        lx2 = cx + half * cos_a
        ly2 = cy + half * sin_a
        tx1 = cx + 4 * sin_a
        ty1 = cy - 4 * cos_a
        tx2 = cx - 4 * sin_a
        ty2 = cy + 4 * cos_a

        return (
            f'<polygon class="window" points="{pts}"/>'
            f'<line x1="{lx1:.2f}" y1="{ly1:.2f}" x2="{lx2:.2f}" y2="{ly2:.2f}" stroke="white" stroke-width="1.5"/>'
            f'<line x1="{tx1:.2f}" y1="{ty1:.2f}" x2="{tx2:.2f}" y2="{ty2:.2f}" stroke="white" stroke-width="1.5"/>'
        )

    def _render_door(self, door: Door) -> str:
        if door.hinge_point is None:
            return ""

        hx, hy = self._to_svg(*door.hinge_point)
        wall_a = math.radians(door.wall_angle)
        leaf_a = wall_a + math.pi / 2
        leaf_len = door.swing_radius * self.scale

        ex = hx + leaf_len * math.cos(leaf_a)
        ey = hy - leaf_len * math.sin(leaf_a)

        cls = "ext-door" if door.is_exterior else "door"
        arc_pts = " ".join(
            f"{hx + leaf_len * math.cos(wall_a + (math.pi/2)*(i/18)):.2f},"
            f"{hy - leaf_len * math.sin(wall_a + (math.pi/2)*(i/18)):.2f}"
            for i in range(19)
        )

        return (
            f'<line class="{cls}" x1="{hx:.2f}" y1="{hy:.2f}" x2="{ex:.2f}" y2="{ey:.2f}"/>'
            f'<polyline class="door-arc" points="{arc_pts}"/>'
        )

    # ------------------------------------------------------------------
    # Plot boundary / site annotations
    # ------------------------------------------------------------------

    @staticmethod
    def _polygon_area(pts):
        n = len(pts)
        if n < 3:
            return 0.0
        area = 0.0
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            area += x1 * y2 - x2 * y1
        return abs(area) / 2.0

    def _render_plot_boundary(self, boundary) -> str:
        pts = " ".join(self._pt(x, y) for x, y in boundary)
        return f'<polygon class="plot-boundary" points="{pts}"/>'

    def _render_plot_label(self, boundary) -> str:
        if not boundary:
            return ""
        xs = [p[0] for p in boundary]
        ys = [p[1] for p in boundary]
        # place label just inside the top-left corner of the plot
        lx = min(xs) + (max(xs) - min(xs)) * 0.01 + 0.4
        ly = max(ys) - (max(ys) - min(ys)) * 0.01 - 0.4
        sx, sy = self._to_svg(lx, ly)
        area = self._polygon_area(boundary)
        return (f'<text class="plot-boundary-label" x="{sx:.2f}" y="{sy:.2f}">'
                f'PLOT  {area:.1f} m²</text>')

    def _render_compass(self) -> str:
        """Compact compass rose in the top-right corner of the canvas."""
        r = 20.0
        cx = self._svg_w - self.margin - r - 2
        cy = self.margin + r + 2
        parts = [
            f'<circle class="compass-ring" cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}"/>',
            # north half of the needle (filled)
            f'<polygon class="compass-north" '
            f'points="{cx:.2f},{cy - r * 0.82:.2f} '
            f'{cx - r * 0.30:.2f},{cy:.2f} '
            f'{cx + r * 0.30:.2f},{cy:.2f}"/>',
            # south half of the needle (outline only)
            f'<polygon class="compass-south" '
            f'points="{cx:.2f},{cy + r * 0.82:.2f} '
            f'{cx - r * 0.30:.2f},{cy:.2f} '
            f'{cx + r * 0.30:.2f},{cy:.2f}"/>',
            # "N" label above the ring
            f'<text class="compass-label" x="{cx:.2f}" '
            f'y="{cy - r - 5:.2f}" text-anchor="middle">N</text>',
        ]
        return "".join(parts)

    # ------------------------------------------------------------------
    # Sprint A — schedule, compliance, dimensions
    # ------------------------------------------------------------------

    draw_dimensions = True
    draw_schedule = True
    draw_compliance = True
    panel_w = 280

    def _ensure_report_data(self, plan):
        meta = getattr(plan, "metadata", None)
        if meta is None:
            try:
                plan.metadata = {}
                meta = plan.metadata
            except Exception:
                return
        if "room_schedule" not in meta:
            try:
                from beld.schedule import attach_schedule
                attach_schedule(plan)
            except Exception:
                pass
        if "compliance_report" not in meta:
            try:
                from beld.compliance import attach_compliance
                attach_compliance(plan)
            except Exception:
                pass

    def _render_dimensions(self, plan):
        import math
        parts = []
        for room in getattr(plan, "rooms", []) or []:
            poly = getattr(room, "polygon", None)
            if poly is None:
                continue
            if poly.area < 2.5:
                continue
            minx, miny, maxx, maxy = poly.bounds
            w, d = maxx - minx, maxy - miny
            yd = miny - 0.5
            x1, y1 = self._to_svg(minx, yd)
            x2, y2 = self._to_svg(maxx, yd)
            parts.append(f'<line class="dim-line" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"/>')
            parts.append(f'<text class="dim-text" x="{(x1+x2)/2:.1f}" y="{y1+9:.1f}" text-anchor="middle">{w:.1f}</text>')
            xd = minx - 0.5
            x3, y3 = self._to_svg(xd, miny)
            x4, y4 = self._to_svg(xd, maxy)
            parts.append(f'<line class="dim-line" x1="{x3:.1f}" y1="{y3:.1f}" x2="{x4:.1f}" y2="{y4:.1f}"/>')
            parts.append(f'<text class="dim-text" x="{x3-4:.1f}" y="{(y3+y4)/2:.1f}" text-anchor="end" dominant-baseline="middle">{d:.1f}</text>')
        boundary = (getattr(plan, "metadata", None) or {}).get("plot_boundary")
        if boundary:
            n = len(boundary)
            xs = [p[0] for p in boundary]
            ys = [p[1] for p in boundary]
            pcx = (min(xs) + max(xs)) / 2
            pcy = (min(ys) + max(ys)) / 2
            for i in range(n):
                p1, p2 = boundary[i], boundary[(i + 1) % n]
                L = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
                mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
                dx, dy = p2[0] - p1[0], p2[1] - p1[1]
                nx, ny = dy, -dx
                nl = math.hypot(nx, ny)
                if nl == 0:
                    continue
                nx, ny = nx / nl, ny / nl
                if (mx + nx * 0.1 - pcx) ** 2 + (my + ny * 0.1 - pcy) ** 2 < (mx - pcx) ** 2 + (my - pcy) ** 2:
                    nx, ny = -nx, -ny
                ox, oy = mx + nx * 1.4, my + ny * 1.4
                sx, sy = self._to_svg(ox, oy)
                parts.append(f'<text class="dim-text plot-edge" x="{sx:.1f}" y="{sy:.1f}" text-anchor="middle" dominant-baseline="middle">{L:.1f}m</text>')
        return "".join(parts)

    def _render_schedule_block(self, plan):
        sched = (getattr(plan, "metadata", None) or {}).get("room_schedule")
        if not sched:
            return ""
        pw = getattr(self, "panel_w", 280)
        px = self._svg_w - pw + 8
        y = 20
        entries = sched.get("entries", [])
        box_h = 30 + len(entries) * 13 + 30
        parts = [f'<rect class="panel-bg" x="{px-4}" y="{y-14}" width="{pw-8}" height="{box_h}"/>']
        parts.append(f'<text class="panel-title" x="{px}" y="{y}">ROOM SCHEDULE</text>')
        y += 14
        parts.append(f'<text class="panel-head" x="{px}" y="{y}">Room</text>')
        parts.append(f'<text class="panel-head" x="{px+100}" y="{y}" text-anchor="end">W</text>')
        parts.append(f'<text class="panel-head" x="{px+135}" y="{y}" text-anchor="end">D</text>')
        parts.append(f'<text class="panel-head" x="{px+185}" y="{y}" text-anchor="end">Area</text>')
        parts.append(f'<text class="panel-head" x="{px+225}" y="{y}" text-anchor="end">O</text>')
        y += 12
        for e in entries:
            nm = (e.get("name") or "")[:12]
            parts.append(f'<text class="panel-text" x="{px}" y="{y}">{nm}</text>')
            parts.append(f'<text class="panel-text" x="{px+100}" y="{y}" text-anchor="end">{e.get("width_m",0):.1f}</text>')
            parts.append(f'<text class="panel-text" x="{px+135}" y="{y}" text-anchor="end">{e.get("depth_m",0):.1f}</text>')
            parts.append(f'<text class="panel-text" x="{px+185}" y="{y}" text-anchor="end">{e.get("area_m2",0):.1f}</text>')
            parts.append(f'<text class="panel-text" x="{px+225}" y="{y}" text-anchor="end">{e.get("orientation","")}</text>')
            y += 13
        y += 4
        parts.append(f'<text class="panel-head" x="{px}" y="{y}">TOTAL {sched.get("total_area_m2",0):.1f} m2 ({sched.get("n_rooms",0)} rooms)</text>')
        return "".join(parts)

    def _render_compliance_block(self, plan):
        meta = getattr(plan, "metadata", None) or {}
        rep = meta.get("compliance_report")
        if not rep:
            return ""
        sched = meta.get("room_schedule") or {}
        sched_h = 30 + len(sched.get("entries", [])) * 13 + 30 if sched else 0
        pw = getattr(self, "panel_w", 280)
        px = self._svg_w - pw + 8
        y = 20 + sched_h + 20
        rules = rep.get("rules", [])
        box_h = 30 + max(1, len(rep.get("errors", [])) or min(15, len(rules))) * 12 + 30
        parts = [f'<rect class="panel-bg" x="{px-4}" y="{y-14}" width="{pw-8}" height="{box_h}"/>']
        parts.append(f'<text class="panel-title" x="{px}" y="{y}">COMPLIANCE ({rep.get("authority","?")})</text>')
        y += 12
        passed = rep.get("passed", False)
        status = "PASS" if passed else f"{rep.get('n_errors',0)} ERRORS"
        cls = "panel-ok" if passed else "panel-err"
        parts.append(f'<text class="{cls}" x="{px}" y="{y}">{status} / {rep.get("n_rules",0)} rules</text>')
        y += 12
        errs = rep.get("errors", [])
        if errs:
            for e in errs[:12]:
                parts.append(f'<text class="panel-err" x="{px}" y="{y}">! {e.get("code","")}</text>')
                y += 12
        else:
            for r in rules[:15]:
                parts.append(f'<text class="panel-text" x="{px}" y="{y}">ok {r.get("code","")}</text>')
                y += 12
        return "".join(parts)

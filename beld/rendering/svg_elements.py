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
            ".setback-line{fill:none;stroke:#c84;stroke-width:1.2;stroke-dasharray:6,3;stroke-opacity:0.85;}"
            ".buildable-envelope{fill:#88b870;fill-opacity:0.06;stroke:none;}"
            ".sunpath-summer{fill:none;stroke:#e88;stroke-width:0.8;stroke-opacity:0.45;}"
            ".sunpath-winter{fill:none;stroke:#68a;stroke-width:0.8;stroke-opacity:0.45;}"
            ".driveway{fill:none;stroke:#468;stroke-width:1.5;stroke-dasharray:3,3;}"
            ".gate-line{stroke:#2a5;stroke-width:2.5;}"
            ".gate-post{stroke:#2a5;stroke-width:2.0;}"
            ".gate-label{font-family:'Helvetica Neue',Arial,sans-serif;font-size:8px;font-weight:700;fill:#2a5;}"
            ".furniture{fill:#f0e8d8;stroke:#8a7a5a;stroke-width:0.6;fill-opacity:0.9;}"
            ".furniture-bed{fill:#e8dcc4;}"
            ".furniture-sofa{fill:#d4c8b0;}"
            ".furniture-table{fill:#e8dcc4;}"
            ".furniture-counter{fill:#d0d0d0;stroke:#666;}"
            ".furniture-island{fill:#c0c0c0;stroke:#666;}"
            ".furniture-car{fill:#d8d8e0;stroke:#333;stroke-width:1.0;}"
            ".furniture-wc{fill:#f0f0f0;stroke:#666;}"
            ".furniture-basin{fill:#f0f0f0;stroke:#666;}"
            ".furniture-shower{fill:#e0e8f0;stroke:#666;}"
            ".furniture-dining_table{fill:#e8dcc4;}"
            ".mat-swatch{stroke:#999;stroke-width:0.5;}"
            ".mat-label{font-family:'Helvetica Neue',Arial,sans-serif;font-size:9px;fill:#333;}"
            ".opening-tag{font-family:'Helvetica Neue',Arial,sans-serif;font-size:8px;font-weight:700;fill:#444;}"
            ".sun-hour-label{font-family:'Helvetica Neue',Arial,sans-serif;font-size:8px;fill:#c66;}"
            ".sun-hour-dot{fill:#c66;}"
            "</style>"
        )

    def _render_room(self, room: Room) -> str:
        pts = " ".join(self._pt(x, y) for x, y in room.polygon.exterior.coords[:-1])
        c = room.polygon.centroid
        cx, cy = self._to_svg(c.x, c.y)
        area = room.polygon.area if room.polygon else 0.0
        title = (room.room_type or "room").upper()
        lines = [
            f'<polygon class="room" points="{pts}"/>',
            f'<text class="label" x="{cx:.2f}" y="{cy:.2f}" dy="-2">',
            f'<tspan>{title}</tspan>',
            f'<tspan class="label-sub" x="{cx:.2f}" dy="13">{area:.1f} m²</tspan>',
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
        """Compact compass rose — top-left, below the title block."""
        r = 13.0
        cx = 45.0
        cy = 88.0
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

    def _render_schedule_block(self, plan, y0=6):
        sched = (getattr(plan, "metadata", None) or {}).get("room_schedule")
        if not sched:
            return "", 0
        pw = getattr(self, "panel_w", 280)
        px = self._svg_w - pw + 8
        y = y0 + 14
        entries = sched.get("entries", [])
        box_h = 30 + len(entries) * 13 + 30
        parts = [f'<rect class="panel-bg" x="{px-4}" y="{y0}" width="{pw-8}" height="{box_h}"/>']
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
        return "".join(parts), box_h

    def _render_compliance_block(self, plan, y0=6):
        meta = getattr(plan, "metadata", None) or {}
        rep = meta.get("compliance_report")
        if not rep:
            return "", 0
        pw = getattr(self, "panel_w", 280)
        px = self._svg_w - pw + 8
        y = y0 + 14
        rules = rep.get("rules", [])
        box_h = 30 + max(1, len(rep.get("errors", [])) or min(15, len(rules))) * 12 + 30
        parts = [f'<rect class="panel-bg" x="{px-4}" y="{y0}" width="{pw-8}" height="{box_h}"/>']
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
        return "".join(parts), box_h

    # ------------------------------------------------------------------
    # Sprint B — site context: setback, envelope, sun path, gate, driveway
    # ------------------------------------------------------------------

    draw_setbacks = True
    draw_sunpath = True
    draw_driveway = True
    road_side_default = "north"
    setback_front_m = 3.0
    setback_rear_m = 3.0
    setback_side_m = 1.5

    def _road_side(self, plan):
        meta = getattr(plan, "metadata", None) or {}
        return meta.get("road_side") or getattr(self, "road_side_default", "north")

    def _plot_boundary(self, plan):
        return (getattr(plan, "metadata", None) or {}).get("plot_boundary")

    def _polygon_svg_points(self, poly):
        pts = []
        for x, y in poly:
            sx, sy = self._to_svg(x, y)
            pts.append(f"{sx:.1f},{sy:.1f}")
        return " ".join(pts)

    def _render_buildable_envelope(self, plan):
        from beld.site import compute_setback_envelope
        b = self._plot_boundary(plan)
        if not b:
            return ""
        env = compute_setback_envelope(
            b, front=self.setback_front_m, rear=self.setback_rear_m,
            side=self.setback_side_m, road_side=self._road_side(plan),
        )
        if not env:
            return ""
        return f'<polygon class="buildable-envelope" points="{self._polygon_svg_points(env)}"/>'

    def _render_setbacks(self, plan):
        from beld.site import compute_setback_envelope
        b = self._plot_boundary(plan)
        if not b:
            return ""
        env = compute_setback_envelope(
            b, front=self.setback_front_m, rear=self.setback_rear_m,
            side=self.setback_side_m, road_side=self._road_side(plan),
        )
        if not env:
            return ""
        return f'<polygon class="setback-line" points="{self._polygon_svg_points(env)}"/>'

    def _render_sun_path(self, plan):
        from beld.site import sun_path_points
        b = self._plot_boundary(plan)
        if not b:
            return ""
        xs = [p[0] for p in b]; ys = [p[1] for p in b]
        cx = (min(xs) + max(xs)) / 2
        cy = (min(ys) + max(ys)) / 2
        size = min(max(xs) - min(xs), max(ys) - min(ys))
        R = size * 0.4
        parts = []
        for dec, cls in [(23.44, "sunpath-summer"), (-23.44, "sunpath-winter")]:
            pts = sun_path_points(22.3, dec, 3)
            if len(pts) < 2:
                continue
            sp2 = []
            for x_n, y_n, _ in pts:
                x = cx + x_n * R
                y = cy + y_n * R
                sx, sy = self._to_svg(x, y)
                sp2.append(f"{sx:.1f},{sy:.1f}")
            parts.append(f'<polyline class="{cls}" points="{" ".join(sp2)}"/>')
        return "".join(parts)

    def _render_gate(self, plan):
        from beld.site import compute_gate_and_driveway
        b = self._plot_boundary(plan)
        if not b:
            return ""
        info = compute_gate_and_driveway(b, getattr(plan, "rooms", []),
                                          road_side=self._road_side(plan))
        if not info:
            return ""
        ax, ay = info["gate_a"]; bx, by = info["gate_b"]
        asx, asy = self._to_svg(ax, ay)
        bsx, bsy = self._to_svg(bx, by)
        cx, cy = info["gate_center"]
        rs = info.get("road_side", "north")
        if rs == "north": px, py = ax, ay + 0.4; qx, qy = bx, by + 0.4
        elif rs == "south": px, py = ax, ay - 0.4; qx, qy = bx, by - 0.4
        elif rs == "east": px, py = ax + 0.4, ay; qx, qy = bx + 0.4, by
        else: px, py = ax - 0.4, ay; qx, qy = bx - 0.4, by
        psx, psy = self._to_svg(px, py)
        qsx, qsy = self._to_svg(qx, qy)
        if rs == "north": lx, ly = cx, cy + 0.8
        elif rs == "south": lx, ly = cx, cy - 0.8
        elif rs == "east": lx, ly = cx + 0.8, cy
        else: lx, ly = cx - 0.8, cy
        lsx, lsy = self._to_svg(lx, ly)
        return "".join([
            f'<line class="gate-line" x1="{asx:.1f}" y1="{asy:.1f}" x2="{bsx:.1f}" y2="{bsy:.1f}"/>',
            f'<line class="gate-post" x1="{asx:.1f}" y1="{asy:.1f}" x2="{psx:.1f}" y2="{psy:.1f}"/>',
            f'<line class="gate-post" x1="{bsx:.1f}" y1="{bsy:.1f}" x2="{qsx:.1f}" y2="{qsy:.1f}"/>',
            f'<text class="gate-label" x="{lsx:.1f}" y="{lsy:.1f}" text-anchor="middle">GATE</text>',
        ])

    def _render_driveway(self, plan):
        from beld.site import compute_gate_and_driveway
        b = self._plot_boundary(plan)
        if not b:
            return ""
        info = compute_gate_and_driveway(b, getattr(plan, "rooms", []),
                                          road_side=self._road_side(plan))
        if not info:
            return ""
        path = info["driveway_path"]
        if len(path) < 2:
            return ""
        pts = []
        for x, y in path:
            sx, sy = self._to_svg(x, y)
            pts.append(f"{sx:.1f},{sy:.1f}")
        return f'<polyline class="driveway" points="{" ".join(pts)}"/>'

    # ------------------------------------------------------------------
    # Sprint C — furniture, cost, materials
    # ------------------------------------------------------------------

    draw_furniture = True
    draw_cost = True
    draw_materials = True
    cost_rate_per_sqft = 2000.0

    def _render_furniture(self, plan):
        from beld.presentation import furniture_for_room
        parts = []
        for room in getattr(plan, "rooms", []) or []:
            for kind, x, y, w, d in furniture_for_room(room):
                x1, y1 = self._to_svg(x, y)
                x2, y2 = self._to_svg(x + w, y + d)
                sx = min(x1, x2); sy = min(y1, y2)
                sw = abs(x2 - x1); sh = abs(y2 - y1)
                parts.append(
                    f'<rect class="furniture furniture-{kind}" '
                    f'x="{sx:.1f}" y="{sy:.1f}" width="{sw:.1f}" height="{sh:.1f}"/>'
                )
        return "".join(parts)

    def _render_cost_block(self, plan, y0=6):
        from beld.presentation import estimate_cost
        cost = estimate_cost(plan, rate_per_sqft=self.cost_rate_per_sqft)
        meta = getattr(plan, "metadata", None)
        if meta is None:
            try:
                plan.metadata = {}; meta = plan.metadata
            except Exception:
                pass
        if meta is not None:
            meta["cost_estimate"] = cost
        pw = getattr(self, "panel_w", 280)
        px = self._svg_w - pw + 8
        parts = []
        box_h = 30 + 3 * 12 + 14
        parts.append(f'<rect class="panel-bg" x="{px-4}" y="{y0}" width="{pw-8}" height="{box_h}"/>')
        y = y0 + 14
        parts.append(f'<text class="panel-title" x="{px}" y="{y}">COST ESTIMATE</text>')
        y += 14
        parts.append(f'<text class="panel-text" x="{px}" y="{y}">Built-up: {cost["built_up_m2"]:.1f} m2 ({cost["built_up_sqft"]:.0f} sqft)</text>')
        y += 12
        parts.append(f'<text class="panel-text" x="{px}" y="{y}">Rate: Rs {cost["rate_per_sqft"]:.0f}/sqft</text>')
        y += 12
        parts.append(f'<text class="panel-head" x="{px}" y="{y}">TOTAL: Rs {cost["total_inr"]/100000:.1f} L</text>')
        return "".join(parts), box_h

    def _render_materials_block(self, plan, y0=6):
        from beld.presentation import MATERIALS
        pw = getattr(self, "panel_w", 280)
        px = self._svg_w - pw + 8
        box_h = 30 + len(MATERIALS) * 14 + 16
        parts = [f'<rect class="panel-bg" x="{px-4}" y="{y0}" width="{pw-8}" height="{box_h}"/>']
        y = y0 + 14
        parts.append(f'<text class="panel-title" x="{px}" y="{y}">MATERIAL PALETTE</text>')
        y += 16
        for m in MATERIALS:
            parts.append(f'<rect class="mat-swatch" x="{px}" y="{y-9}" width="12" height="12" fill="{m["color"]}"/>')
            parts.append(f'<text class="mat-label" x="{px+20}" y="{y}">{m["name"]}</text>')
            y += 14
        return "".join(parts), box_h

    # ------------------------------------------------------------------
    # Sprint D — architect's sheet: title block, scale bar, openings, legend
    # ------------------------------------------------------------------

    draw_title_block = True
    draw_scale_bar = True
    draw_openings = True
    draw_legend = True

    def _render_title_block(self, plan):
        from datetime import datetime
        tx, ty = 10, 15
        date = datetime.now().strftime("%Y-%m-%d")
        return "".join([
            f'<text class="panel-title" x="{tx}" y="{ty}">RESIDENTIAL DESIGN</text>',
            f'<text class="panel-text" x="{tx}" y="{ty+13}">2 BHK · 500 m² · Vadodara</text>',
            f'<text class="panel-text" x="{tx}" y="{ty+25}">Sheet A-001 · {date}</text>',
            f'<text class="panel-err" x="{tx}" y="{ty+37}">NOT FOR CONSTRUCTION</text>',
        ])

    def _render_scale_bar(self, plan):
        bar_x = 15
        bar_y = self._svg_h - 30
        seg_px = getattr(self, "scale", 40)
        n = 5
        bar_h = 5
        parts = []
        for i in range(n):
            x = bar_x + i * seg_px
            fill = "#222" if i % 2 == 0 else "#fff"
            parts.append(
                f'<rect x="{x:.1f}" y="{bar_y:.1f}" width="{seg_px}" '
                f'height="{bar_h}" fill="{fill}" stroke="#222" stroke-width="0.5"/>'
            )
        for i in range(n + 1):
            x = bar_x + i * seg_px
            parts.append(
                f'<text class="panel-text" x="{x:.1f}" y="{bar_y - 3:.1f}" '
                f'text-anchor="middle">{i}</text>'
            )
        parts.append(
            f'<text class="panel-text" x="{bar_x + n * seg_px + 8:.1f}" '
            f'y="{bar_y + bar_h:.1f}">m</text>'
        )
        return "".join(parts)

    def _render_openings_block(self, plan, y0=6):
        doors = getattr(plan, "doors", []) or []
        windows = getattr(plan, "windows", []) or []
        n_total = len(doors) + len(windows)
        if n_total == 0:
            return "", 0
        pw = getattr(self, "panel_w", 280)
        px = self._svg_w - pw + 8
        box_h = 30 + n_total * 11 + 14
        parts = [f'<rect class="panel-bg" x="{px-4}" y="{y0}" width="{pw-8}" height="{box_h}"/>']
        y = y0 + 14
        parts.append(f'<text class="panel-title" x="{px}" y="{y}">OPENING SCHEDULE</text>')
        y += 12
        parts.append(f'<text class="panel-head" x="{px}" y="{y}">Tag</text>')
        parts.append(f'<text class="panel-head" x="{px+35}" y="{y}">Type</text>')
        parts.append(f'<text class="panel-head" x="{px+180}" y="{y}" text-anchor="end">W</text>')
        parts.append(f'<text class="panel-head" x="{px+225}" y="{y}" text-anchor="end">H</text>')
        y += 11
        for i, d in enumerate(doors, 1):
            dt = (getattr(d, "door_type", "door") or "door")[:14]
            dw = getattr(d, "width", 0) or 0
            parts.append(f'<text class="panel-text" x="{px}" y="{y}">D{i}</text>')
            parts.append(f'<text class="panel-text" x="{px+35}" y="{y}">{dt}</text>')
            parts.append(f'<text class="panel-text" x="{px+180}" y="{y}" text-anchor="end">{dw:.2f}</text>')
            parts.append(f'<text class="panel-text" x="{px+225}" y="{y}" text-anchor="end">2.10</text>')
            y += 11
        for i, w in enumerate(windows, 1):
            wt = (getattr(w, "window_type", "window") or "window")[:14]
            ww = getattr(w, "width", 0) or 0
            wh = getattr(w, "height", 0) or 0
            parts.append(f'<text class="panel-text" x="{px}" y="{y}">W{i}</text>')
            parts.append(f'<text class="panel-text" x="{px+35}" y="{y}">{wt}</text>')
            parts.append(f'<text class="panel-text" x="{px+180}" y="{y}" text-anchor="end">{ww:.2f}</text>')
            parts.append(f'<text class="panel-text" x="{px+225}" y="{y}" text-anchor="end">{wh:.2f}</text>')
            y += 11
        return "".join(parts), box_h

    def _render_legend_block(self, plan, y0=6):
        items = [
            ('stroke="#666" stroke-width="1.6" stroke-dasharray="8,5"', "Plot boundary"),
            ('stroke="#c84" stroke-width="1.2" stroke-dasharray="6,3"', "Setback line"),
            ('stroke="#e88" stroke-width="0.8"', "Sun path (summer)"),
            ('stroke="#68a" stroke-width="0.8"', "Sun path (winter)"),
            ('stroke="#2a5" stroke-width="2.5"', "Gate"),
            ('stroke="#468" stroke-width="1.5" stroke-dasharray="3,3"', "Driveway"),
        ]
        pw = getattr(self, "panel_w", 280)
        px = self._svg_w - pw + 8
        box_h = 30 + len(items) * 14 + 14
        parts = [f'<rect class="panel-bg" x="{px-4}" y="{y0}" width="{pw-8}" height="{box_h}"/>']
        y = y0 + 14
        parts.append(f'<text class="panel-title" x="{px}" y="{y}">LEGEND</text>')
        y += 16
        for style, label in items:
            parts.append(f'<line x1="{px}" y1="{y-3}" x2="{px+18}" y2="{y-3}" {style}/>')
            parts.append(f'<text class="mat-label" x="{px+24}" y="{y}">{label}</text>')
            y += 14
        return "".join(parts), box_h

    def _panel_stack_height(self, plan):
        meta = getattr(plan, "metadata", None) or {}
        h = 6
        if getattr(self, "draw_schedule", True):
            n = len((meta.get("room_schedule") or {}).get("entries", []))
            if n:
                h += 30 + n * 13 + 30 + 20
        if getattr(self, "draw_cost", True):
            h += 30 + 3 * 12 + 14 + 20
        if getattr(self, "draw_materials", True):
            h += 30 + 4 * 14 + 16 + 20
        if getattr(self, "draw_compliance", True):
            rep = meta.get("compliance_report") or {}
            errs = rep.get("errors", [])
            rules = rep.get("rules", [])
            n = len(errs) if errs else min(15, len(rules))
            if n:
                h += 30 + max(1, n) * 12 + 30 + 20
        if getattr(self, "draw_openings", True):
            n = (len(getattr(plan, "doors", []) or [])
                 + len(getattr(plan, "windows", []) or []))
            if n:
                h += 30 + n * 11 + 14 + 20
        if getattr(self, "draw_legend", True):
            h += 30 + 6 * 14 + 14 + 20
        return h

    # ------------------------------------------------------------------
    # Sprint E — opening tags + sun-hour ticks
    # ------------------------------------------------------------------

    draw_opening_tags = True
    draw_sunpath_hours = True

    def _render_opening_tags(self, plan):
        import math as _math
        doors = getattr(plan, "doors", []) or []
        windows = getattr(plan, "windows", []) or []
        parts = []
        for i, d in enumerate(doors, 1):
            c = getattr(d, "center", None)
            if c is None:
                continue
            cx_w, cy_w = c
            ang = float(getattr(d, "wall_angle", 0.0) or 0.0)
            swing = getattr(d, "swing_side", "right") or "right"
            perp_sign = -1.0 if swing == "right" else 1.0
            px = cx_w + _math.sin(ang) * 0.32 * perp_sign
            py = cy_w - _math.cos(ang) * 0.32 * perp_sign
            sx, sy = self._to_svg(px, py)
            parts.append(
                f'<text class="opening-tag" x="{sx:.1f}" y="{sy:.1f}" '
                f'text-anchor="middle">D{i}</text>'
            )
        for i, w in enumerate(windows, 1):
            c = getattr(w, "center", None)
            if c is None:
                continue
            cx_w, cy_w = c
            ang = float(getattr(w, "wall_angle", 0.0) or 0.0)
            px = cx_w + _math.sin(ang) * 0.32
            py = cy_w - _math.cos(ang) * 0.32
            sx, sy = self._to_svg(px, py)
            parts.append(
                f'<text class="opening-tag" x="{sx:.1f}" y="{sy:.1f}" '
                f'text-anchor="middle">W{i}</text>'
            )
        return "".join(parts)

    def _render_sunpath_hours(self, plan):
        from beld.environment import sun_tick_points
        b = self._plot_boundary(plan)
        if not b:
            return ""
        xs = [p[0] for p in b]
        ys = [p[1] for p in b]
        cx = (min(xs) + max(xs)) / 2
        cy = (min(ys) + max(ys)) / 2
        size = min(max(xs) - min(xs), max(ys) - min(ys))
        R = size * 0.4
        parts = []
        for x_n, y_n, alt, h in sun_tick_points(22.3, 23.44, (9, 12, 15)):
            x = cx + x_n * R
            y = cy + y_n * R
            sx, sy = self._to_svg(x, y)
            parts.append(
                f'<circle class="sun-hour-dot" cx="{sx:.1f}" cy="{sy:.1f}" r="2.5"/>'
            )
            parts.append(
                f'<text class="sun-hour-label" x="{sx:.1f}" y="{sy - 5:.1f}" '
                f'text-anchor="middle">{h}:00</text>'
            )
        return "".join(parts)

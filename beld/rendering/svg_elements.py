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

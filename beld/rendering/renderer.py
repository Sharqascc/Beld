"""
beld.rendering
--------------
SVG renderer for FloorPlan objects.
"""

from __future__ import annotations

from collections import defaultdict

from beld.models import FloorPlan
from beld.geometry import point_to_t
from .transform import SVGTransformMixin
from .svg_elements import SVGElementMixin


class SVGRenderer(SVGTransformMixin, SVGElementMixin):
    EXTERIOR_WALL_COLOUR = "#1a237e"
    INTERIOR_WALL_COLOUR = "#333333"
    ROOM_FILL = "#f5f5f5"
    ROOM_STROKE = "#444444"
    DOOR_COLOUR = "#1b5e20"
    DOOR_ARC_COLOUR = "#43a047"
    EXT_DOOR_COLOUR = "#c62828"
    WINDOW_FILL = "#4fc3f7"
    WINDOW_STROKE = "#0277bd"
    LABEL_COLOUR = "#444444"

    def __init__(self, scale: float = 60, margin: float = 40):
        self.scale = scale
        self.margin = margin

    def _opening_intervals_by_wall(self, plan: FloorPlan):
        gaps = defaultdict(list)

        for door in plan.doors:
            wall = next((w for w in plan.walls if w.wall_id == door.wall_id), None)
            if wall and wall.length > 0:
                ct = point_to_t(wall, door.center)
                ht = (door.width / 2) / wall.length
                gaps[wall.wall_id].append((max(0.0, ct - ht), min(1.0, ct + ht)))

        for win in plan.windows:
            wall = next((w for w in plan.walls if w.wall_id == win.wall_id), None)
            if wall and wall.length > 0:
                ct = point_to_t(wall, win.center)
                ht = (win.width / 2) / wall.length
                gaps[wall.wall_id].append((max(0.0, ct - ht), min(1.0, ct + ht)))

        merged = {}
        for wall_id, intervals in gaps.items():
            intervals = sorted(intervals)
            out = []
            for a, b in intervals:
                if not out or a > out[-1][1] + 1e-6:
                    out.append([a, b])
                else:
                    out[-1][1] = max(out[-1][1], b)
            merged[wall_id] = [(a, b) for a, b in out]
        return merged

    def render(self, plan: FloorPlan) -> str:
        if not self._setup_transform(plan):
            return "<svg></svg>"

        self._wall_gaps = self._opening_intervals_by_wall(plan)

        self._ensure_report_data(plan)
        if getattr(self, "draw_schedule", True) or getattr(self, "draw_compliance", True):
            self._svg_w += getattr(self, "panel_w", 280)
            try:
                needed = self._panel_stack_height(plan) + 20
                if needed > self._svg_h:
                    self._svg_h = needed
            except Exception:
                pass
        lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self._svg_w:.2f}" height="{self._svg_h:.2f}">',
            self._render_style(),
        ]

        # site annotations (drawn first, behind the building)
        boundary = None
        if getattr(plan, "metadata", None):
            boundary = plan.metadata.get("plot_boundary")
        if boundary:
            lines.append(self._render_plot_boundary(boundary))
            lines.append(self._render_plot_label(boundary))
        lines.append(self._render_compass())
        if getattr(self, "draw_title_block", True):
            try:
                lines.append(self._render_title_block(plan))
            except Exception:
                pass

        if getattr(self, "draw_setbacks", True):
            try:
                lines.append(self._render_buildable_envelope(plan))
                lines.append(self._render_setbacks(plan))
            except Exception:
                pass
        if getattr(self, "draw_sunpath", True):
            try:
                lines.append(self._render_sun_path(plan))
                if getattr(self, "draw_sunpath_hours", True):
                    try:
                        lines.append(self._render_sunpath_hours(plan))
                    except Exception:
                        pass

            except Exception:
                pass
        if getattr(self, "draw_driveway", True):
            try:
                lines.append(self._render_driveway(plan))
                lines.append(self._render_gate(plan))
            except Exception:
                pass
        for room in plan.rooms:
            lines.append(self._render_room(room))
        for wall in plan.walls:
            lines.append(self._render_wall(wall))
        for win in plan.windows:
            lines.append(self._render_window(win))
        for door in plan.doors:
            lines.append(self._render_door(door))

        if getattr(self, "draw_opening_tags", True):
            try:
                lines.append(self._render_opening_tags(plan))
            except Exception:
                pass
        if getattr(self, "draw_furniture", True):
            try:
                lines.append(self._render_furniture(plan))
            except Exception:
                pass
        if getattr(self, "draw_dimensions", True):
            try:
                lines.append(self._render_dimensions(plan))
            except Exception:
                pass
        y_cursor = 6
        if getattr(self, "draw_schedule", True):
            try:
                parts_, h_ = self._render_schedule_block(plan, y_cursor)
                lines.append(parts_); y_cursor += h_ + 20
            except Exception:
                pass
        if getattr(self, "draw_cost", True):
            try:
                parts_, h_ = self._render_cost_block(plan, y_cursor)
                lines.append(parts_); y_cursor += h_ + 20
            except Exception:
                pass
        if getattr(self, "draw_materials", True):
            try:
                parts_, h_ = self._render_materials_block(plan, y_cursor)
                lines.append(parts_); y_cursor += h_ + 20
            except Exception:
                pass
        if getattr(self, "draw_compliance", True):
            try:
                parts_, h_ = self._render_compliance_block(plan, y_cursor)
                lines.append(parts_); y_cursor += h_ + 20
            except Exception:
                pass
        if getattr(self, "draw_openings", True):
            try:
                parts_, h_ = self._render_openings_block(plan, y_cursor)
                lines.append(parts_); y_cursor += h_ + 20
            except Exception:
                pass
        if getattr(self, "draw_legend", True):
            try:
                parts_, h_ = self._render_legend_block(plan, y_cursor)
                lines.append(parts_); y_cursor += h_ + 20
            except Exception:
                pass
        if getattr(self, "draw_scale_bar", True):
            try:
                lines.append(self._render_scale_bar(plan))
            except Exception:
                pass
        lines.append("</svg>")
        return "".join(lines)

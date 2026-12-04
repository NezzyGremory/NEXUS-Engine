"""pygame-ce renderer backend. The only graphics module that imports pygame.

Receives screen-space shapes from :func:`engine.graphics.primitives.resolve`
and rasterizes them onto the window's display surface.

Robustness: shapes entirely off-screen are culled, and geometry with
coordinates beyond ``_SAFE_LIMIT`` pixels is clipped first, because pygame's
rasterizer can effectively hang on huge coordinates.
"""

from __future__ import annotations

import pygame

from engine.core.logger import get_logger
from engine.graphics.camera import Camera2D
from engine.graphics.clipping import Box, boxes_intersect, clip_polygon, clip_segment
from engine.graphics.color import Color
from engine.graphics.commands import DrawCommand
from engine.graphics.primitives import (
    ScreenCircle,
    ScreenLine,
    ScreenPolygon,
    ScreenShape,
    resolve,
)
from engine.graphics.renderer import Renderer, RendererError
from engine.graphics.types import Vec2
from engine.platform.pygame_backend import PygameWindow
from engine.platform.window import Window

_log = get_logger("graphics.pygame")

# Coordinates beyond this many pixels are clipped before rasterizing.
_SAFE_LIMIT = 100_000.0


class PygameRenderer(Renderer):
    def __init__(self, camera: Camera2D | None = None) -> None:
        super().__init__(camera)
        self._window: Window | None = None
        self._pygame_window: PygameWindow | None = None
        self._surface: pygame.Surface | None = None
        self._warned_huge_circle = False

    # -- backend hooks -------------------------------------------------------
    def _initialize(self, window: Window) -> None:
        if not isinstance(window, PygameWindow):
            raise RendererError(f"PygameRenderer needs a PygameWindow, got {type(window).__name__}")
        self._pygame_window = window

    def _begin_frame(self) -> None:
        assert self._pygame_window is not None
        self._surface = self._pygame_window.surface

    def _clear(self, color: Color) -> None:
        assert self._surface is not None
        self._surface.fill(color.rgb)

    def _draw(self, command: DrawCommand) -> None:
        assert self._surface is not None
        self._draw_shape(self._surface, resolve(command, self.camera))

    def _end_frame(self) -> None:
        self._surface = None

    def _shutdown(self) -> None:
        self._surface = None
        self._pygame_window = None

    # -- shape drawing -------------------------------------------------------
    def _draw_shape(self, surface: pygame.Surface, shape: ScreenShape) -> None:
        color = shape.color
        if color.a == 0:
            return
        sw, sh = surface.get_size()
        screen_box: Box = (0.0, 0.0, float(sw), float(sh))
        if not boxes_intersect(shape.bounds(), screen_box):
            return  # fully off-screen

        if color.a == 255:
            self._rasterize(surface, shape, 0, 0, screen_box, color.rgb)
            return

        # Translucent: pygame.draw does not blend, so draw on a temporary
        # per-pixel-alpha surface covering the shape's visible bounds, then blit.
        b = shape.bounds()
        x0, y0 = max(0, int(b[0]) - 1), max(0, int(b[1]) - 1)
        x1, y1 = min(sw, int(b[2]) + 2), min(sh, int(b[3]) + 2)
        if x1 <= x0 or y1 <= y0:
            return
        layer = pygame.Surface((x1 - x0, y1 - y0), pygame.SRCALPHA)
        self._rasterize(layer, shape, x0, y0, screen_box, color.rgba)
        surface.blit(layer, (x0, y0))

    def _rasterize(
        self,
        target: pygame.Surface,
        shape: ScreenShape,
        ox: int,
        oy: int,
        screen_box: Box,
        rgba: tuple[int, ...],
    ) -> None:
        """Draw ``shape`` on ``target``; (ox, oy) is target's origin in screen space."""
        margin = shape.line_width + 2
        clip_box: Box = (
            screen_box[0] - margin,
            screen_box[1] - margin,
            screen_box[2] + margin,
            screen_box[3] + margin,
        )

        def px(p: Vec2) -> tuple[int, int]:
            return (round(p.x) - ox, round(p.y) - oy)

        if isinstance(shape, ScreenLine):
            seg = (
                clip_segment(shape.start, shape.end, clip_box)
                if _is_huge(shape.start, shape.end)
                else (shape.start, shape.end)
            )
            if seg is not None:
                pygame.draw.line(target, rgba, px(seg[0]), px(seg[1]), shape.line_width)
        elif isinstance(shape, ScreenPolygon):
            self._rasterize_polygon(target, shape, rgba, clip_box, px)
        elif isinstance(shape, ScreenCircle):
            self._rasterize_circle(target, shape, rgba, screen_box, ox, oy, px)

    def _rasterize_polygon(self, target, shape: ScreenPolygon, rgba, clip_box: Box, px) -> None:
        pts = shape.points
        if not _is_huge(*pts):
            pygame.draw.polygon(
                target, rgba, [px(p) for p in pts], 0 if shape.filled else shape.line_width
            )
            return
        if shape.filled:
            clipped = clip_polygon(pts, clip_box)
            if len(clipped) >= 3:
                pygame.draw.polygon(target, rgba, [px(p) for p in clipped], 0)
            return
        # Outline: clip each edge separately (clipping the polygon would add fake edges).
        for i, a in enumerate(pts):
            seg = clip_segment(pts[i - 1], a, clip_box)
            if seg is not None:
                pygame.draw.line(target, rgba, px(seg[0]), px(seg[1]), shape.line_width)

    def _rasterize_circle(
        self, target, shape: ScreenCircle, rgba, screen_box: Box, ox: int, oy: int, px
    ) -> None:
        r = shape.radius
        if r <= 0:
            return
        if r <= _SAFE_LIMIT and not _is_huge(shape.center):
            width = 0 if shape.filled else min(shape.line_width, max(1, round(r)))
            pygame.draw.circle(target, rgba, px(shape.center), max(1, round(r)), width)
            return
        # Huge circle: only the "covers the whole screen" case can be drawn exactly.
        min_x, min_y, max_x, max_y = screen_box
        far = max(
            (Vec2(x, y) - shape.center).length() for x in (min_x, max_x) for y in (min_y, max_y)
        )
        if shape.filled and far <= r:
            target.fill(rgba, pygame.Rect(0, 0, *target.get_size()))
            return
        if not self._warned_huge_circle:
            _log.warning(
                "Skipped a circle with radius %.0fpx / far centre: beyond the renderer's "
                "safe limit (further occurrences are not logged)",
                r,
            )
            self._warned_huge_circle = True


def _is_huge(*points: Vec2) -> bool:
    return any(abs(p.x) > _SAFE_LIMIT or abs(p.y) > _SAFE_LIMIT for p in points)

"""2D camera: maps world space (y-up) to screen space (pixels, y-down)."""

from __future__ import annotations

import math

from engine.graphics.types import Rect, Vec2


class Camera2D:
    """Orthographic camera.

    ``position`` is the world point shown at the centre of ``viewport``;
    ``zoom`` is pixels per world unit. ``viewport`` is the target region in
    screen pixels (top-left origin).
    """

    def __init__(
        self,
        position: Vec2 | None = None,
        zoom: float = 1.0,
        viewport: Rect | None = None,
    ) -> None:
        self.position = position or Vec2(0.0, 0.0)
        self.zoom = zoom
        self.viewport = viewport or Rect(0, 0, 1280, 720)

    @property
    def zoom(self) -> float:
        return self._zoom

    @zoom.setter
    def zoom(self, value: float) -> None:
        if not (math.isfinite(value) and value > 0):
            raise ValueError(f"zoom must be a finite number > 0, got {value}")
        self._zoom = float(value)

    def world_to_screen(self, world: Vec2) -> Vec2:
        c = self.viewport.center
        return Vec2(
            c.x + (world.x - self.position.x) * self._zoom,
            c.y - (world.y - self.position.y) * self._zoom,
        )

    def screen_to_world(self, screen: Vec2) -> Vec2:
        c = self.viewport.center
        return Vec2(
            self.position.x + (screen.x - c.x) / self._zoom,
            self.position.y - (screen.y - c.y) / self._zoom,
        )

    def world_length_to_screen(self, length: float) -> float:
        return length * self._zoom

    def visible_world_bounds(self) -> tuple[Vec2, Vec2]:
        """Return ``(bottom_left, top_right)`` of the visible world region."""
        v = self.viewport
        bottom_left = self.screen_to_world(Vec2(v.x, v.y + v.height))
        top_right = self.screen_to_world(Vec2(v.x + v.width, v.y))
        return bottom_left, top_right

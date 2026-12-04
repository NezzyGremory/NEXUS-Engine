"""Resolves world-space draw commands into screen-space primitives.

This is the single place where transform and camera maths are applied, so
every backend receives identical, already-positioned geometry and needs no
knowledge of cameras or transforms. Pure Python, no backend imports.
"""

from __future__ import annotations

from dataclasses import dataclass

from engine.graphics.camera import Camera2D
from engine.graphics.color import Color
from engine.graphics.commands import (
    CircleCommand,
    DrawCommand,
    LineCommand,
    PolygonCommand,
    RectCommand,
)
from engine.graphics.types import Vec2

type Bounds = tuple[float, float, float, float]  # min_x, min_y, max_x, max_y


@dataclass(frozen=True, slots=True)
class ScreenPolygon:
    points: tuple[Vec2, ...]
    color: Color
    filled: bool
    line_width: int

    def bounds(self) -> Bounds:
        pad = 0 if self.filled else self.line_width
        xs = [p.x for p in self.points]
        ys = [p.y for p in self.points]
        return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)


@dataclass(frozen=True, slots=True)
class ScreenCircle:
    center: Vec2
    radius: float  # pixels
    color: Color
    filled: bool
    line_width: int

    def bounds(self) -> Bounds:
        r = self.radius + (0 if self.filled else self.line_width)
        return (self.center.x - r, self.center.y - r, self.center.x + r, self.center.y + r)


@dataclass(frozen=True, slots=True)
class ScreenLine:
    start: Vec2
    end: Vec2
    color: Color
    line_width: int

    def bounds(self) -> Bounds:
        w = self.line_width
        return (
            min(self.start.x, self.end.x) - w,
            min(self.start.y, self.end.y) - w,
            max(self.start.x, self.end.x) + w,
            max(self.start.y, self.end.y) + w,
        )


type ScreenShape = ScreenPolygon | ScreenCircle | ScreenLine


def resolve(command: DrawCommand, camera: Camera2D) -> ScreenShape:
    """Apply ``command.transform`` and ``camera`` and return screen-space geometry."""
    if isinstance(command, RectCommand):
        hw, hh = command.width / 2, command.height / 2
        corners = (Vec2(-hw, -hh), Vec2(hw, -hh), Vec2(hw, hh), Vec2(-hw, hh))
        return _polygon(corners, command, camera)
    if isinstance(command, PolygonCommand):
        return _polygon(command.points, command, camera)
    if isinstance(command, CircleCommand):
        center = camera.world_to_screen(command.transform.transform_point(Vec2(0.0, 0.0)))
        radius = camera.world_length_to_screen(command.radius * command.transform.max_scale)
        return ScreenCircle(center, radius, command.color, command.filled, command.line_width)
    if isinstance(command, LineCommand):
        t = command.transform
        return ScreenLine(
            camera.world_to_screen(t.transform_point(command.start)),
            camera.world_to_screen(t.transform_point(command.end)),
            command.color,
            command.line_width,
        )
    raise TypeError(f"unsupported draw command: {command!r}")


def _polygon(
    local_points: tuple[Vec2, ...], command: RectCommand | PolygonCommand, camera: Camera2D
) -> ScreenPolygon:
    world = command.transform.transform_points(local_points)
    screen = tuple(camera.world_to_screen(p) for p in world)
    return ScreenPolygon(screen, command.color, command.filled, command.line_width)

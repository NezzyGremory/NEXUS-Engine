"""Draw commands: immutable, world-space descriptions of what to draw.

Shapes are defined in *local* space and placed by ``transform``. Rectangles
and circles are centred on the local origin. ``line_width`` is in screen
pixels and is not affected by camera zoom.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from engine.graphics.color import Color
from engine.graphics.transform import IDENTITY, Transform
from engine.graphics.types import Vec2


def _check_line_width(width: int) -> None:
    if isinstance(width, bool) or not isinstance(width, int) or width < 1:
        raise ValueError(f"line_width must be an int >= 1, got {width!r}")


def _check_size(name: str, value: float) -> None:
    if not (math.isfinite(value) and value >= 0):
        raise ValueError(f"{name} must be a finite number >= 0, got {value}")


@dataclass(frozen=True, slots=True)
class DrawCommand:
    """Base class of all draw commands."""


@dataclass(frozen=True, slots=True)
class RectCommand(DrawCommand):
    width: float
    height: float
    color: Color
    transform: Transform = IDENTITY
    filled: bool = True
    line_width: int = 1

    def __post_init__(self) -> None:
        _check_size("width", self.width)
        _check_size("height", self.height)
        _check_line_width(self.line_width)


@dataclass(frozen=True, slots=True)
class CircleCommand(DrawCommand):
    """Circle; radius is scaled by the transform's larger axis scale (no ellipses)."""

    radius: float
    color: Color
    transform: Transform = IDENTITY
    filled: bool = True
    line_width: int = 1

    def __post_init__(self) -> None:
        _check_size("radius", self.radius)
        _check_line_width(self.line_width)


@dataclass(frozen=True, slots=True)
class LineCommand(DrawCommand):
    start: Vec2
    end: Vec2
    color: Color
    transform: Transform = IDENTITY
    line_width: int = 1

    def __post_init__(self) -> None:
        if not (self.start.is_finite() and self.end.is_finite()):
            raise ValueError("line endpoints must be finite")
        _check_line_width(self.line_width)


@dataclass(frozen=True, slots=True)
class PolygonCommand(DrawCommand):
    points: tuple[Vec2, ...] = field(default_factory=tuple)
    color: Color = field(default_factory=lambda: Color(255, 255, 255))
    transform: Transform = IDENTITY
    filled: bool = True
    line_width: int = 1

    def __post_init__(self) -> None:
        object.__setattr__(self, "points", tuple(self.points))  # freeze any iterable
        if len(self.points) < 3:
            raise ValueError("a polygon needs at least 3 points")
        if not all(p.is_finite() for p in self.points):
            raise ValueError("polygon points must be finite")
        _check_line_width(self.line_width)

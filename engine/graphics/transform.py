"""2D transform: position, rotation and scale.

Conventions (see ADR 0006): world space is y-up, rotation is in **radians**,
counter-clockwise positive. Points are scaled first, then rotated, then
translated (the usual T * R * S order).
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass, field, replace

from engine.graphics.types import Vec2

_EPS = 1e-12


@dataclass(frozen=True, slots=True)
class Transform:
    position: Vec2 = field(default_factory=Vec2)
    rotation: float = 0.0
    scale: Vec2 = field(default_factory=lambda: Vec2(1.0, 1.0))

    def __post_init__(self) -> None:
        if not (self.position.is_finite() and self.scale.is_finite()):
            raise ValueError("Transform position and scale must be finite")
        if not math.isfinite(self.rotation):
            raise ValueError("Transform rotation must be finite")

    # -- functional updates ----------------------------------------------
    def with_position(self, x: float, y: float) -> Transform:
        return replace(self, position=Vec2(x, y))

    def with_rotation(self, radians: float) -> Transform:
        return replace(self, rotation=radians)

    def with_scale(self, sx: float, sy: float | None = None) -> Transform:
        """Set scale; a single value scales both axes uniformly."""
        return replace(self, scale=Vec2(sx, sx if sy is None else sy))

    # -- coordinate mapping ----------------------------------------------
    def transform_point(self, local: Vec2) -> Vec2:
        """Local space -> parent/world space."""
        scaled = Vec2(local.x * self.scale.x, local.y * self.scale.y)
        return scaled.rotated(self.rotation) + self.position

    def transform_points(self, points: Iterable[Vec2]) -> list[Vec2]:
        return [self.transform_point(p) for p in points]

    def inverse_transform_point(self, world: Vec2) -> Vec2:
        """World space -> local space. Raises if either scale axis is zero."""
        if abs(self.scale.x) < _EPS or abs(self.scale.y) < _EPS:
            raise ValueError("cannot invert a transform with zero scale")
        unrotated = (world - self.position).rotated(-self.rotation)
        return Vec2(unrotated.x / self.scale.x, unrotated.y / self.scale.y)

    @property
    def max_scale(self) -> float:
        """Largest absolute axis scale; used to scale radii of circles."""
        return max(abs(self.scale.x), abs(self.scale.y))


IDENTITY = Transform()

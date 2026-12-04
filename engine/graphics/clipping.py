"""Pure geometry clipping against an axis-aligned box.

Backends use this to keep rasterizers away from absurd coordinates (very high
zoom can produce shapes millions of pixels wide, which some rasterizers
cannot handle). Clipping against a box that contains the visible area leaves
the visible result unchanged.
"""

from __future__ import annotations

from collections.abc import Sequence

from engine.graphics.types import Vec2

Box = tuple[float, float, float, float]  # min_x, min_y, max_x, max_y


def boxes_intersect(a: Box, b: Box) -> bool:
    return a[0] <= b[2] and a[2] >= b[0] and a[1] <= b[3] and a[3] >= b[1]


def clip_segment(p0: Vec2, p1: Vec2, box: Box) -> tuple[Vec2, Vec2] | None:
    """Liang-Barsky. Returns the part of the segment inside ``box``, or None."""
    min_x, min_y, max_x, max_y = box
    dx, dy = p1.x - p0.x, p1.y - p0.y
    t0, t1 = 0.0, 1.0
    for p, q in (
        (-dx, p0.x - min_x),
        (dx, max_x - p0.x),
        (-dy, p0.y - min_y),
        (dy, max_y - p0.y),
    ):
        if p == 0:
            if q < 0:
                return None  # parallel to this edge and outside
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    return Vec2(p0.x + t0 * dx, p0.y + t0 * dy), Vec2(p0.x + t1 * dx, p0.y + t1 * dy)


def clip_polygon(points: Sequence[Vec2], box: Box) -> list[Vec2]:
    """Sutherland-Hodgman. Returns the clipped vertex list (empty if fully outside).

    Concave polygons may gain edges running along the box boundary; keep the box
    larger than the visible area so those edges stay off-screen.
    """
    min_x, min_y, max_x, max_y = box

    def clip_edge(pts: list[Vec2], inside, intersect) -> list[Vec2]:
        out: list[Vec2] = []
        for i, cur in enumerate(pts):
            prev = pts[i - 1]
            if inside(cur):
                if not inside(prev):
                    out.append(intersect(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(intersect(prev, cur))
        return out

    def at_x(x: float):
        return lambda a, b: Vec2(x, a.y + (b.y - a.y) * (x - a.x) / (b.x - a.x))

    def at_y(y: float):
        return lambda a, b: Vec2(a.x + (b.x - a.x) * (y - a.y) / (b.y - a.y), y)

    pts = list(points)
    for inside, intersect in (
        (lambda p: p.x >= min_x, at_x(min_x)),
        (lambda p: p.x <= max_x, at_x(max_x)),
        (lambda p: p.y >= min_y, at_y(min_y)),
        (lambda p: p.y <= max_y, at_y(max_y)),
    ):
        if not pts:
            break
        pts = clip_edge(pts, inside, intersect)
    return pts

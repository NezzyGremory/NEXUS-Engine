import pytest

from engine.graphics.clipping import boxes_intersect, clip_polygon, clip_segment
from engine.graphics.types import Vec2

BOX = (0.0, 0.0, 10.0, 10.0)


def test_boxes_intersect():
    assert boxes_intersect(BOX, (5, 5, 20, 20))
    assert boxes_intersect(BOX, (10, 10, 20, 20))  # touching counts
    assert not boxes_intersect(BOX, (11, 0, 20, 10))


def test_segment_fully_inside_unchanged():
    assert clip_segment(Vec2(1, 1), Vec2(9, 9), BOX) == (Vec2(1, 1), Vec2(9, 9))


def test_segment_fully_outside_rejected():
    assert clip_segment(Vec2(-5, -5), Vec2(-1, 20), BOX) is None
    assert clip_segment(Vec2(20, 0), Vec2(30, 10), BOX) is None


def test_segment_crossing_is_clipped_to_box():
    a, b = clip_segment(Vec2(-10, 5), Vec2(20, 5), BOX)
    assert (a, b) == (Vec2(0, 5), Vec2(10, 5))


def test_diagonal_clip():
    a, b = clip_segment(Vec2(-5, -5), Vec2(15, 15), BOX)
    assert (a.x, a.y, b.x, b.y) == pytest.approx((0, 0, 10, 10))


def test_parallel_segment_outside_rejected():
    assert clip_segment(Vec2(-5, 20), Vec2(15, 20), BOX) is None


def test_huge_segment_is_clipped_finitely():
    a, b = clip_segment(Vec2(-1e12, 5), Vec2(1e12, 5), BOX)
    assert (a, b) == (Vec2(0, 5), Vec2(10, 5))


def test_polygon_inside_unchanged():
    tri = [Vec2(1, 1), Vec2(9, 1), Vec2(5, 9)]
    assert clip_polygon(tri, BOX) == tri


def test_polygon_outside_is_empty():
    assert clip_polygon([Vec2(20, 20), Vec2(30, 20), Vec2(25, 30)], BOX) == []


def test_polygon_enclosing_box_becomes_the_box():
    big = [Vec2(-1e9, -1e9), Vec2(1e9, -1e9), Vec2(1e9, 1e9), Vec2(-1e9, 1e9)]
    clipped = clip_polygon(big, BOX)
    xs = sorted({p.x for p in clipped})
    ys = sorted({p.y for p in clipped})
    assert xs == [0, 10]
    assert ys == [0, 10]
    assert len(clipped) == 4


def test_polygon_partial_overlap_stays_inside_box():
    sq = [Vec2(5, 5), Vec2(15, 5), Vec2(15, 15), Vec2(5, 15)]
    clipped = clip_polygon(sq, BOX)
    assert all(0 <= p.x <= 10 and 0 <= p.y <= 10 for p in clipped)
    assert {(p.x, p.y) for p in clipped} == {(5, 5), (10, 5), (10, 10), (5, 10)}

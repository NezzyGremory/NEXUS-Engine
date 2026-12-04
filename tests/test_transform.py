import math

import pytest

from engine.graphics.transform import IDENTITY, Transform
from engine.graphics.types import Vec2


def close(a: Vec2, b: Vec2, tol: float = 1e-9) -> bool:
    return abs(a.x - b.x) < tol and abs(a.y - b.y) < tol


def test_identity_leaves_points_unchanged():
    assert IDENTITY.transform_point(Vec2(3, -4)) == Vec2(3, -4)


def test_translation():
    t = Transform(position=Vec2(10, 20))
    assert t.transform_point(Vec2(1, 2)) == Vec2(11, 22)


def test_scale_non_uniform():
    t = Transform(scale=Vec2(2, 3))
    assert t.transform_point(Vec2(1, 1)) == Vec2(2, 3)


def test_rotation_quarter_turn_is_counter_clockwise():
    t = Transform(rotation=math.pi / 2)
    assert close(t.transform_point(Vec2(1, 0)), Vec2(0, 1))
    assert close(t.transform_point(Vec2(0, 1)), Vec2(-1, 0))


def test_order_is_scale_then_rotate_then_translate():
    t = Transform(position=Vec2(5, 5), rotation=math.pi / 2, scale=Vec2(2, 1))
    # (1,0) -> scale (2,0) -> rotate (0,2) -> translate (5,7)
    assert close(t.transform_point(Vec2(1, 0)), Vec2(5, 7))


def test_transform_points_preserves_order():
    t = Transform(position=Vec2(1, 1))
    assert t.transform_points([Vec2(0, 0), Vec2(1, 0)]) == [Vec2(1, 1), Vec2(2, 1)]


@pytest.mark.parametrize(
    "t",
    [
        Transform(),
        Transform(Vec2(3, -2), 0.7, Vec2(2, 0.5)),
        Transform(Vec2(-100, 50), -2.5, Vec2(-1, 3)),
        Transform(Vec2(0, 0), math.pi, Vec2(0.1, 0.1)),
    ],
)
def test_inverse_round_trip(t):
    for p in (Vec2(0, 0), Vec2(1, 2), Vec2(-7.5, 3.25)):
        assert close(t.inverse_transform_point(t.transform_point(p)), p, 1e-9)


@pytest.mark.parametrize("scale", [Vec2(0, 1), Vec2(1, 0)])
def test_inverse_with_zero_scale_raises(scale):
    with pytest.raises(ValueError):
        Transform(scale=scale).inverse_transform_point(Vec2(1, 1))


def test_functional_updates_do_not_mutate():
    t = Transform()
    t2 = t.with_position(1, 2).with_rotation(0.5).with_scale(3)
    assert t == IDENTITY
    assert (t2.position, t2.rotation, t2.scale) == (Vec2(1, 2), 0.5, Vec2(3, 3))
    assert t.with_scale(2, 5).scale == Vec2(2, 5)


def test_max_scale_uses_absolute_value():
    assert Transform(scale=Vec2(-4, 2)).max_scale == 4


def test_non_finite_values_rejected():
    with pytest.raises(ValueError):
        Transform(position=Vec2(math.nan, 0))
    with pytest.raises(ValueError):
        Transform(rotation=math.inf)
    with pytest.raises(ValueError):
        Transform(scale=Vec2(math.inf, 1))


def test_vec2_operations():
    a, b = Vec2(1, 2), Vec2(3, 5)
    assert a + b == Vec2(4, 7)
    assert b - a == Vec2(2, 3)
    assert a * 2 == 2 * a == Vec2(2, 4)
    assert -a == Vec2(-1, -2)
    assert tuple(a) == (1, 2)
    assert Vec2(3, 4).length() == 5

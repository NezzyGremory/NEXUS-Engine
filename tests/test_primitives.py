import math

import pytest

from engine.graphics.camera import Camera2D
from engine.graphics.color import RED, WHITE
from engine.graphics.commands import (
    CircleCommand,
    DrawCommand,
    LineCommand,
    PolygonCommand,
    RectCommand,
)
from engine.graphics.primitives import ScreenCircle, ScreenLine, ScreenPolygon, resolve
from engine.graphics.transform import Transform
from engine.graphics.types import Rect, Vec2


@pytest.fixture
def camera():
    return Camera2D(viewport=Rect(0, 0, 800, 600))  # world origin at (400, 300), zoom 1


def pts(shape):
    return [(round(p.x, 6), round(p.y, 6)) for p in shape.points]


def test_rect_corners_centered_on_transform_position(camera):
    cmd = RectCommand(20, 10, RED, Transform(position=Vec2(0, 0)))
    shape = resolve(cmd, camera)
    assert isinstance(shape, ScreenPolygon)
    assert pts(shape) == [(390, 305), (410, 305), (410, 295), (390, 295)]
    assert shape.filled and shape.color == RED


def test_rect_translation_and_zoom(camera):
    camera.zoom = 2
    shape = resolve(RectCommand(10, 10, RED, Transform(position=Vec2(5, 0))), camera)
    # x spans world 0..10 -> 400..420; y spans -5..5 -> 310..290
    assert pts(shape) == [(400, 310), (420, 310), (420, 290), (400, 290)]


def test_rect_rotation_90_degrees(camera):
    shape = resolve(RectCommand(20, 10, RED, Transform(rotation=math.pi / 2)), camera)
    xs = sorted({round(p.x) for p in shape.points})
    ys = sorted({round(p.y) for p in shape.points})
    assert xs == [395, 405]  # width/height swapped
    assert ys == [290, 310]


def test_rect_scale_applies_to_size(camera):
    shape = resolve(RectCommand(10, 10, RED, Transform(scale=Vec2(2, 3))), camera)
    xs = [p.x for p in shape.points]
    ys = [p.y for p in shape.points]
    assert (max(xs) - min(xs), max(ys) - min(ys)) == (20, 30)


def test_circle_center_and_radius(camera):
    camera.zoom = 2
    shape = resolve(CircleCommand(10, WHITE, Transform(position=Vec2(3, 4))), camera)
    assert isinstance(shape, ScreenCircle)
    assert shape.center == Vec2(406, 292)
    assert shape.radius == 20


def test_circle_radius_uses_largest_scale(camera):
    shape = resolve(CircleCommand(10, WHITE, Transform(scale=Vec2(0.5, 3))), camera)
    assert shape.radius == 30


def test_circle_outline_properties_carried(camera):
    shape = resolve(CircleCommand(5, WHITE, filled=False, line_width=3), camera)
    assert not shape.filled and shape.line_width == 3


def test_line_endpoints_transformed(camera):
    t = Transform(position=Vec2(10, 0), scale=Vec2(2, 2))
    shape = resolve(LineCommand(Vec2(0, 0), Vec2(5, 5), RED, t, line_width=4), camera)
    assert isinstance(shape, ScreenLine)
    assert shape.start == Vec2(410, 300)
    assert shape.end == Vec2(420, 290)
    assert shape.line_width == 4


def test_polygon_points_transformed_in_order(camera):
    tri = (Vec2(0, 0), Vec2(10, 0), Vec2(0, 10))
    shape = resolve(PolygonCommand(tri, RED, Transform(position=Vec2(1, 1))), camera)
    assert pts(shape) == [(401, 299), (411, 299), (401, 289)]


def test_polygon_outline_flag(camera):
    tri = (Vec2(0, 0), Vec2(1, 0), Vec2(0, 1))
    shape = resolve(PolygonCommand(tri, RED, filled=False, line_width=2), camera)
    assert not shape.filled and shape.line_width == 2


def test_camera_position_shifts_everything(camera):
    camera.position = Vec2(100, 0)
    shape = resolve(CircleCommand(1, WHITE, Transform(position=Vec2(100, 0))), camera)
    assert shape.center == Vec2(400, 300)


def test_bounds_include_outline_padding():
    filled = ScreenCircle(Vec2(10, 10), 5, WHITE, True, 3)
    outline = ScreenCircle(Vec2(10, 10), 5, WHITE, False, 3)
    assert filled.bounds() == (5, 5, 15, 15)
    assert outline.bounds() == (2, 2, 18, 18)
    line = ScreenLine(Vec2(0, 0), Vec2(10, 5), WHITE, 2)
    assert line.bounds() == (-2, -2, 12, 7)
    poly = ScreenPolygon((Vec2(0, 0), Vec2(4, 0), Vec2(0, 4)), WHITE, True, 1)
    assert poly.bounds() == (0, 0, 4, 4)


def test_unknown_command_type_rejected(camera):
    with pytest.raises(TypeError):
        resolve(DrawCommand(), camera)


# -- command validation ------------------------------------------------------
@pytest.mark.parametrize(
    "factory",
    [
        lambda: RectCommand(-1, 1, RED),
        lambda: RectCommand(1, float("nan"), RED),
        lambda: RectCommand(1, 1, RED, line_width=0),
        lambda: CircleCommand(-0.1, RED),
        lambda: CircleCommand(float("inf"), RED),
        lambda: CircleCommand(1, RED, line_width=1.5),
        lambda: LineCommand(Vec2(0, 0), Vec2(float("nan"), 0), RED),
        lambda: LineCommand(Vec2(0, 0), Vec2(1, 1), RED, line_width=-1),
        lambda: PolygonCommand((Vec2(0, 0), Vec2(1, 1)), RED),
        lambda: PolygonCommand((Vec2(0, 0), Vec2(1, 1), Vec2(float("inf"), 0)), RED),
    ],
)
def test_invalid_commands_rejected(factory):
    with pytest.raises(ValueError):
        factory()


def test_polygon_points_frozen_to_tuple_and_commands_immutable():
    cmd = PolygonCommand([Vec2(0, 0), Vec2(1, 0), Vec2(0, 1)], RED)
    assert isinstance(cmd.points, tuple)
    with pytest.raises(AttributeError):
        cmd.color = WHITE  # type: ignore[misc]


def test_zero_size_shapes_are_valid():
    RectCommand(0, 0, RED)
    CircleCommand(0, RED)

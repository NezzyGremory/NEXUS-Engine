import pytest

from engine.graphics.camera import Camera2D
from engine.graphics.color import BLACK, RED, WHITE
from engine.graphics.commands import CircleCommand, LineCommand, PolygonCommand, RectCommand
from engine.graphics.headless_renderer import HeadlessRenderer
from engine.graphics.primitives import ScreenCircle, ScreenLine, ScreenPolygon
from engine.graphics.transform import Transform
from engine.graphics.types import Vec2
from engine.platform.headless import HeadlessWindow


@pytest.fixture
def renderer():
    w = HeadlessWindow()
    w.open("t", 800, 600)
    r = HeadlessRenderer()
    r.initialize(w)
    return r


def test_records_commands_in_order_with_exact_values(renderer):
    renderer.begin_frame()
    renderer.clear(BLACK)
    t = Transform(position=Vec2(1, 2))
    renderer.draw_rect(t, 10, 20, RED, filled=False, line_width=3)
    renderer.draw_circle(t, 4, WHITE)
    renderer.draw_line(Vec2(0, 0), Vec2(1, 1), RED, line_width=2)
    renderer.draw_polygon([Vec2(0, 0), Vec2(1, 0), Vec2(0, 1)], WHITE, transform=t)
    renderer.end_frame()
    assert renderer.last_frame == (
        RectCommand(10, 20, RED, t, False, 3),
        CircleCommand(4, WHITE, t),
        LineCommand(Vec2(0, 0), Vec2(1, 1), RED, line_width=2),
        PolygonCommand((Vec2(0, 0), Vec2(1, 0), Vec2(0, 1)), WHITE, t),
    )
    assert renderer.last_clear_color == BLACK


def test_resolved_shapes_use_camera(renderer):
    renderer.camera.position = Vec2(10, 0)
    renderer.begin_frame()
    renderer.draw_circle(Transform(position=Vec2(10, 0)), 5, RED)
    renderer.draw_line(Vec2(10, 0), Vec2(11, 0), RED)
    renderer.end_frame()
    circle, line = renderer.last_frame_shapes
    assert isinstance(circle, ScreenCircle) and circle.center == Vec2(400, 300)
    assert isinstance(line, ScreenLine) and line.end == Vec2(401, 300)


def test_shape_types_for_each_primitive(renderer):
    renderer.begin_frame()
    renderer.draw_rect(Transform(), 1, 1, RED)
    renderer.draw_polygon([Vec2(0, 0), Vec2(1, 0), Vec2(0, 1)], RED)
    renderer.end_frame()
    assert all(isinstance(s, ScreenPolygon) for s in renderer.last_frame_shapes)


def test_frames_are_isolated(renderer):
    renderer.begin_frame()
    renderer.clear(RED)
    renderer.draw_circle(Transform(), 1, RED)
    renderer.end_frame()
    renderer.begin_frame()
    assert renderer.commands == [] and renderer.clear_color is None
    renderer.end_frame()
    assert renderer.last_frame == ()
    assert renderer.last_clear_color is None


def test_counters(renderer):
    for _ in range(3):
        renderer.begin_frame()
        renderer.draw_circle(Transform(), 1, RED)
        renderer.draw_circle(Transform(), 2, RED)
        renderer.end_frame()
    assert renderer.frame_count == 3
    assert renderer.total_draw_calls == 6


def test_last_frame_unaffected_by_frame_in_progress(renderer):
    renderer.begin_frame()
    renderer.draw_circle(Transform(), 1, RED)
    renderer.end_frame()
    renderer.begin_frame()
    renderer.draw_circle(Transform(), 2, RED)
    renderer.draw_circle(Transform(), 3, RED)
    assert len(renderer.last_frame) == 1
    assert len(renderer.commands) == 2


def test_invalid_draw_arguments_raise_before_recording(renderer):
    renderer.begin_frame()
    with pytest.raises(ValueError):
        renderer.draw_circle(Transform(), -1, RED)
    with pytest.raises(ValueError):
        renderer.draw_polygon([Vec2(0, 0)], RED)
    assert renderer.commands == []


def test_constructor_camera():
    cam = Camera2D(zoom=3)
    assert HeadlessRenderer(cam).camera is cam

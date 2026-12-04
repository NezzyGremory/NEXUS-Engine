"""PygameRenderer pixel-level checks on SDL's dummy video driver."""

import subprocess
import sys
import textwrap

import pygame
import pytest

from engine.graphics.color import BLACK, Color
from engine.graphics.pygame_renderer import PygameRenderer
from engine.graphics.transform import Transform
from engine.graphics.types import Vec2
from engine.platform.pygame_backend import PygameWindow

pytestmark = pytest.mark.integration

RED = Color(255, 0, 0)
GREEN = Color(0, 255, 0)
BLUE = Color(0, 0, 255)
WHITE = Color(255, 255, 255)


@pytest.fixture
def rig():
    window = PygameWindow()
    window.open("px", 200, 100)  # world origin maps to pixel (100, 50)
    renderer = PygameRenderer()
    renderer.initialize(window)
    yield renderer, window
    renderer.shutdown()
    window.close()


def px(window, x, y):
    return tuple(window.surface.get_at((x, y)))[:3]


def frame(renderer, clear=BLACK):
    renderer.begin_frame()
    renderer.clear(clear)


def test_clear_fills_surface(rig):
    renderer, window = rig
    frame(renderer, Color(10, 20, 30))
    renderer.end_frame()
    assert px(window, 0, 0) == (10, 20, 30)
    assert px(window, 199, 99) == (10, 20, 30)


def test_filled_rect_pixels(rig):
    renderer, window = rig
    frame(renderer)
    renderer.draw_rect(Transform(), 40, 20, RED)  # covers x 80..120, y 40..60
    renderer.end_frame()
    assert px(window, 100, 50) == (255, 0, 0)
    assert px(window, 85, 45) == (255, 0, 0)
    assert px(window, 60, 50) == (0, 0, 0)
    assert px(window, 100, 80) == (0, 0, 0)


def test_rect_outline_leaves_center_empty(rig):
    renderer, window = rig
    frame(renderer)
    renderer.draw_rect(Transform(), 60, 40, RED, filled=False, line_width=2)
    renderer.end_frame()
    assert px(window, 100, 50) == (0, 0, 0)
    assert px(window, 100, 31) == (255, 0, 0)  # top edge (y = 50 - 20)


def test_world_y_axis_points_up_on_screen(rig):
    renderer, window = rig
    frame(renderer)
    renderer.draw_circle(Transform(position=Vec2(0, 30)), 5, GREEN)
    renderer.end_frame()
    assert px(window, 100, 20) == (0, 255, 0)  # 30 world units up -> y = 50 - 30
    assert px(window, 100, 80) == (0, 0, 0)


def test_circle_filled_and_outline(rig):
    renderer, window = rig
    frame(renderer)
    renderer.draw_circle(Transform(position=Vec2(-50, 0)), 20, BLUE)
    renderer.draw_circle(Transform(position=Vec2(50, 0)), 20, WHITE, filled=False, line_width=2)
    renderer.end_frame()
    assert px(window, 50, 50) == (0, 0, 255)
    assert px(window, 150, 50) == (0, 0, 0)  # hollow centre
    assert px(window, 169, 50) == (255, 255, 255)  # on the ring


def test_line_pixels(rig):
    renderer, window = rig
    frame(renderer)
    renderer.draw_line(Vec2(-40, 0), Vec2(40, 0), RED, line_width=3)
    renderer.end_frame()
    assert px(window, 100, 50) == (255, 0, 0)
    assert px(window, 70, 50) == (255, 0, 0)
    assert px(window, 100, 70) == (0, 0, 0)


def test_polygon_fill(rig):
    renderer, window = rig
    frame(renderer)
    renderer.draw_polygon([Vec2(-20, -20), Vec2(20, -20), Vec2(0, 20)], GREEN)
    renderer.end_frame()
    assert px(window, 100, 60) == (0, 255, 0)  # inside, below centre
    assert px(window, 100, 25) == (0, 0, 0)  # above the apex


def test_camera_zoom_and_position_affect_output(rig):
    renderer, window = rig
    renderer.camera.zoom = 2
    renderer.camera.position = Vec2(10, 0)
    frame(renderer)
    renderer.draw_circle(Transform(position=Vec2(10, 0)), 5, RED)  # at screen centre, r=10px
    renderer.end_frame()
    assert px(window, 100, 50) == (255, 0, 0)
    assert px(window, 108, 50) == (255, 0, 0)
    assert px(window, 115, 50) == (0, 0, 0)


def test_translucent_shape_blends_with_background(rig):
    renderer, window = rig
    frame(renderer, Color(0, 0, 100))
    renderer.draw_rect(Transform(), 40, 40, Color(255, 0, 0, 128))
    renderer.end_frame()
    r, g, b = px(window, 100, 50)
    assert 120 <= r <= 135  # ~50% red over black
    assert g == 0
    assert 45 <= b <= 55  # ~50% of the blue background remains
    assert px(window, 10, 10) == (0, 0, 100)  # outside unaffected


def test_fully_transparent_draws_nothing(rig):
    renderer, window = rig
    frame(renderer, Color(1, 2, 3))
    renderer.draw_rect(Transform(), 100, 100, Color(255, 0, 0, 0))
    renderer.end_frame()
    assert px(window, 100, 50) == (1, 2, 3)


def test_translucent_shape_partly_offscreen(rig):
    renderer, window = rig
    frame(renderer)
    renderer.draw_rect(Transform(position=Vec2(-100, 0)), 60, 60, Color(255, 255, 255, 128))
    renderer.end_frame()
    assert px(window, 0, 50)[0] > 100


def test_offscreen_shapes_are_culled_without_error(rig):
    renderer, window = rig
    frame(renderer)
    renderer.draw_circle(Transform(position=Vec2(5000, 5000)), 10, RED)
    renderer.draw_rect(Transform(position=Vec2(-5000, 0)), 10, 10, RED)
    renderer.draw_line(Vec2(900, 900), Vec2(1000, 1000), RED)
    renderer.end_frame()
    assert px(window, 100, 50) == (0, 0, 0)


def test_surface_survives_across_frames_and_window_resize(rig):
    renderer, window = rig
    pygame.display.set_mode((300, 150), pygame.RESIZABLE)
    frame(renderer)
    assert renderer.camera.viewport.width == 300
    renderer.draw_circle(Transform(), 10, RED)
    renderer.end_frame()
    assert px(window, 150, 75) == (255, 0, 0)


def test_frame_presents_via_window(rig):
    renderer, window = rig
    frame(renderer)
    renderer.end_frame()
    window.present()  # must not raise


# Pygame's rasterizer effectively hangs on huge coordinates; the renderer must stay
# finite. Run in a subprocess with a hard timeout so a regression fails instead of
# freezing the whole test run.
_HUGE_SCRIPT = textwrap.dedent(
    """
    import os
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    from engine.graphics.color import Color
    from engine.graphics.pygame_renderer import PygameRenderer
    from engine.graphics.transform import Transform
    from engine.graphics.types import Vec2
    from engine.platform.pygame_backend import PygameWindow

    w = PygameWindow(); w.open("huge", 200, 100)
    r = PygameRenderer(); r.initialize(w)
    r.begin_frame(); r.clear(Color(0, 0, 0))
    red = Color(255, 0, 0)
    # polygon, line and circle with absurd coordinates, filled and outlined
    r.draw_polygon([Vec2(-1e12, -1e12), Vec2(1e12, -1e12), Vec2(0, 1e12)], red)
    r.draw_polygon([Vec2(-1e12, -1e12), Vec2(1e12, -1e12), Vec2(0, 1e12)], red, filled=False)
    r.draw_line(Vec2(-1e12, 0), Vec2(1e12, 5), red, line_width=3)
    r.draw_circle(Transform(), 1e12, Color(0, 255, 0))          # covers the whole screen
    r.draw_circle(Transform(position=Vec2(1e9, 0)), 1e12, red, filled=False)  # skipped
    r.draw_circle(Transform(position=Vec2(1e12, 0)), 5, red)
    r.end_frame()
    print("covered", tuple(w.surface.get_at((100, 50)))[:3])
    """
)


def test_huge_coordinates_do_not_hang_and_huge_filled_circle_covers_screen():
    result = subprocess.run(
        [sys.executable, "-I", "-c", _HUGE_SCRIPT],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    # the later opaque green full-screen circle ends up on top
    assert "covered (0, 255, 0)" in result.stdout


# -- clipping branches, in-process (coordinates above the safe limit but still cheap) ----
FAR = 500_000.0


def test_filled_polygon_beyond_safe_limit_is_clipped_correctly(rig):
    renderer, window = rig
    frame(renderer)
    # A triangle far larger than the screen whose interior covers the screen centre.
    renderer.draw_polygon([Vec2(-FAR, -FAR), Vec2(FAR, -FAR), Vec2(0, FAR)], RED)
    renderer.end_frame()
    assert px(window, 100, 50) == (255, 0, 0)
    assert px(window, 0, 0) == (255, 0, 0)
    assert px(window, 199, 99) == (255, 0, 0)


def test_filled_polygon_beyond_safe_limit_outside_screen_draws_nothing(rig):
    renderer, window = rig
    frame(renderer)
    # Huge polygon that lies entirely to the right of the screen.
    renderer.draw_polygon([Vec2(1000, -FAR), Vec2(FAR, -FAR), Vec2(FAR, FAR), Vec2(1000, FAR)], RED)
    renderer.end_frame()
    assert px(window, 100, 50) == (0, 0, 0)


def test_polygon_outline_beyond_safe_limit_draws_visible_edge(rig):
    renderer, window = rig
    frame(renderer)
    # The edge from (-FAR, 0) to (FAR, 0) passes through the screen at world y = 0.
    renderer.draw_polygon(
        [Vec2(-FAR, 0), Vec2(FAR, 0), Vec2(0, FAR)], GREEN, filled=False, line_width=3
    )
    renderer.end_frame()
    assert px(window, 100, 50) == (0, 255, 0)
    assert px(window, 100, 80) == (0, 0, 0)


def test_line_beyond_safe_limit_is_clipped(rig):
    renderer, window = rig
    frame(renderer)
    renderer.draw_line(Vec2(-FAR, 0), Vec2(FAR, 0), BLUE, line_width=3)
    renderer.draw_line(Vec2(-FAR, 40), Vec2(-FAR + 1, 400), RED)  # misses the screen entirely
    renderer.end_frame()
    assert px(window, 10, 50) == (0, 0, 255)
    assert px(window, 190, 50) == (0, 0, 255)


def test_translucent_shape_beyond_safe_limit(rig):
    renderer, window = rig
    frame(renderer)
    renderer.draw_polygon(
        [Vec2(-FAR, -FAR), Vec2(FAR, -FAR), Vec2(0, FAR)], Color(255, 255, 255, 128)
    )
    renderer.end_frame()
    assert 120 <= px(window, 100, 50)[0] <= 135


def test_huge_filled_circle_covering_screen_fills_it(rig):
    renderer, window = rig
    frame(renderer)
    renderer.draw_circle(Transform(), FAR, BLUE)
    renderer.end_frame()
    assert px(window, 0, 0) == (0, 0, 255)
    assert px(window, 199, 99) == (0, 0, 255)


def test_huge_circle_not_covering_screen_is_skipped_with_one_warning(rig, caplog):
    renderer, window = rig
    frame(renderer)
    with caplog.at_level("WARNING", logger="nexus.graphics.pygame"):
        renderer.draw_circle(Transform(position=Vec2(FAR, 0)), FAR / 2, RED)  # does not cover
        renderer.draw_circle(Transform(), FAR, RED, filled=False)  # hollow: not drawable
    renderer.end_frame()
    assert px(window, 100, 50) == (0, 0, 0)
    assert len([r for r in caplog.records if "Skipped a circle" in r.message]) == 1


def test_zero_radius_circle_draws_nothing(rig):
    renderer, window = rig
    frame(renderer)
    renderer.draw_circle(Transform(), 0, RED)
    renderer.end_frame()
    assert px(window, 100, 50) == (0, 0, 0)

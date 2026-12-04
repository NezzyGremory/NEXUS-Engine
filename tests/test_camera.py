import pytest

from engine.graphics.camera import Camera2D
from engine.graphics.types import Rect, Vec2


def cam(**kw):
    kw.setdefault("viewport", Rect(0, 0, 800, 600))
    return Camera2D(**kw)


def test_camera_position_maps_to_viewport_center():
    c = cam(position=Vec2(12, -7), zoom=3)
    assert c.world_to_screen(Vec2(12, -7)) == Vec2(400, 300)


def test_y_axis_is_flipped_between_world_and_screen():
    c = cam()
    assert c.world_to_screen(Vec2(10, 20)) == Vec2(410, 280)  # up in world = smaller screen y
    assert c.world_to_screen(Vec2(-10, -20)) == Vec2(390, 320)


def test_zoom_scales_distance_from_center():
    c = cam(zoom=2)
    assert c.world_to_screen(Vec2(10, 20)) == Vec2(420, 260)


def test_camera_translation():
    c = cam(position=Vec2(5, 5), zoom=2)
    assert c.world_to_screen(Vec2(6, 6)) == Vec2(402, 298)
    assert c.world_to_screen(Vec2(5, 5)) == Vec2(400, 300)


def test_viewport_offset():
    c = cam(viewport=Rect(100, 50, 200, 100))
    assert c.world_to_screen(Vec2(0, 0)) == Vec2(200, 100)


def test_screen_to_world_known_values():
    c = cam(position=Vec2(5, 5), zoom=2)
    assert c.screen_to_world(Vec2(402, 298)) == Vec2(6, 6)
    assert c.screen_to_world(Vec2(400, 300)) == Vec2(5, 5)


@pytest.mark.parametrize(
    "camera",
    [
        cam(),
        cam(position=Vec2(-33.5, 120), zoom=0.25),
        cam(position=Vec2(7, 7), zoom=17.3, viewport=Rect(10, 20, 333, 444)),
    ],
)
def test_round_trip_both_directions(camera):
    for p in (Vec2(0, 0), Vec2(1.5, -2.5), Vec2(1000, 1000), Vec2(-0.001, 0.002)):
        back = camera.screen_to_world(camera.world_to_screen(p))
        assert back.x == pytest.approx(p.x, abs=1e-9)
        assert back.y == pytest.approx(p.y, abs=1e-9)
    for s in (Vec2(0, 0), Vec2(400, 300), Vec2(799, 599)):
        back = camera.world_to_screen(camera.screen_to_world(s))
        assert back.x == pytest.approx(s.x, abs=1e-9)
        assert back.y == pytest.approx(s.y, abs=1e-9)


def test_visible_world_bounds():
    c = cam(zoom=2)
    bottom_left, top_right = c.visible_world_bounds()
    assert bottom_left == Vec2(-200, -150)
    assert top_right == Vec2(200, 150)


def test_visible_bounds_follow_position_and_zoom():
    c = cam(position=Vec2(100, 0), zoom=4)
    bl, tr = c.visible_world_bounds()
    assert (bl, tr) == (Vec2(0, -75), Vec2(200, 75))


def test_length_conversion():
    assert cam(zoom=2.5).world_length_to_screen(4) == 10


@pytest.mark.parametrize("bad", [0, -1, float("nan"), float("inf")])
def test_invalid_zoom_rejected(bad):
    with pytest.raises(ValueError):
        cam(zoom=bad)
    c = cam()
    with pytest.raises(ValueError):
        c.zoom = bad
    assert c.zoom == 1.0  # unchanged after rejected assignment


def test_rect_validation_and_helpers():
    with pytest.raises(ValueError):
        Rect(0, 0, -1, 5)
    r = Rect(10, 20, 30, 40)
    assert r.center == Vec2(25, 40)
    assert r.contains(Vec2(10, 20))
    assert not r.contains(Vec2(41, 40))

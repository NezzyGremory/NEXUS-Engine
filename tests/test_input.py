import pytest

from engine.core.event import EventBus
from engine.platform.events import (
    KeyDown,
    KeyUp,
    MouseButtonDown,
    MouseButtonUp,
    MouseMoved,
    MouseWheel,
    WindowFocusLost,
)
from engine.platform.input import Input
from engine.platform.keys import Key, MouseButton


@pytest.fixture
def rig():
    bus, inp = EventBus(), Input()
    inp.attach(bus)
    return bus, inp


def test_key_press_and_hold(rig):
    bus, inp = rig
    bus.dispatch(KeyDown(Key.SPACE))
    assert inp.is_key_down(Key.SPACE)
    assert inp.was_key_pressed(Key.SPACE)
    assert not inp.was_key_released(Key.SPACE)
    inp.begin_frame()
    assert inp.is_key_down(Key.SPACE)
    assert not inp.was_key_pressed(Key.SPACE)


def test_key_release(rig):
    bus, inp = rig
    bus.dispatch(KeyDown(Key.A))
    inp.begin_frame()
    bus.dispatch(KeyUp(Key.A))
    assert not inp.is_key_down(Key.A)
    assert inp.was_key_released(Key.A)
    inp.begin_frame()
    assert not inp.was_key_released(Key.A)


def test_repeated_keydown_is_not_a_new_press(rig):
    bus, inp = rig
    bus.dispatch(KeyDown(Key.A))
    inp.begin_frame()
    bus.dispatch(KeyDown(Key.A))
    assert not inp.was_key_pressed(Key.A)


def test_keyup_without_keydown_is_ignored(rig):
    bus, inp = rig
    bus.dispatch(KeyUp(Key.A))
    assert not inp.was_key_released(Key.A)


def test_press_and_release_within_one_frame(rig):
    bus, inp = rig
    bus.dispatch(KeyDown(Key.A))
    bus.dispatch(KeyUp(Key.A))
    assert inp.was_key_pressed(Key.A)
    assert inp.was_key_released(Key.A)
    assert not inp.is_key_down(Key.A)


def test_mouse_position_and_delta_accumulate_per_frame(rig):
    bus, inp = rig
    bus.dispatch(MouseMoved(10, 20, 10, 20))
    bus.dispatch(MouseMoved(15, 18, 5, -2))
    assert inp.mouse_position == (15, 18)
    assert inp.mouse_delta == (15, 18)
    inp.begin_frame()
    assert inp.mouse_position == (15, 18)
    assert inp.mouse_delta == (0, 0)


def test_mouse_buttons(rig):
    bus, inp = rig
    bus.dispatch(MouseButtonDown(MouseButton.LEFT, 3, 4))
    assert inp.is_mouse_button_down(MouseButton.LEFT)
    assert inp.was_mouse_button_pressed(MouseButton.LEFT)
    assert inp.mouse_position == (3, 4)
    inp.begin_frame()
    bus.dispatch(MouseButtonUp(MouseButton.LEFT, 5, 6))
    assert not inp.is_mouse_button_down(MouseButton.LEFT)
    assert inp.was_mouse_button_released(MouseButton.LEFT)
    assert inp.mouse_position == (5, 6)
    assert not inp.is_mouse_button_down(MouseButton.RIGHT)


def test_wheel_accumulates_and_resets(rig):
    bus, inp = rig
    bus.dispatch(MouseWheel(0, 1))
    bus.dispatch(MouseWheel(0.5, 2))
    assert inp.mouse_wheel == (0.5, 3)
    inp.begin_frame()
    assert inp.mouse_wheel == (0.0, 0.0)


def test_focus_loss_releases_everything(rig):
    bus, inp = rig
    bus.dispatch(KeyDown(Key.W))
    bus.dispatch(MouseButtonDown(MouseButton.LEFT, 0, 0))
    inp.begin_frame()
    bus.dispatch(WindowFocusLost())
    assert not inp.is_key_down(Key.W)
    assert not inp.is_mouse_button_down(MouseButton.LEFT)
    assert inp.was_key_released(Key.W)
    assert inp.was_mouse_button_released(MouseButton.LEFT)


def test_detach_stops_tracking(rig):
    bus, inp = rig
    inp.detach()
    bus.dispatch(KeyDown(Key.A))
    assert not inp.is_key_down(Key.A)
    inp.attach(bus)  # can re-attach
    bus.dispatch(KeyDown(Key.A))
    assert inp.is_key_down(Key.A)


def test_double_attach_rejected(rig):
    bus, inp = rig
    with pytest.raises(RuntimeError):
        inp.attach(bus)

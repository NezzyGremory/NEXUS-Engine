import pytest

from engine.platform.events import KeyDown, WindowResized
from engine.platform.factory import create_window
from engine.platform.headless import HeadlessWindow
from engine.platform.keys import Key
from engine.platform.window import WindowError


def test_open_close_lifecycle():
    w = HeadlessWindow()
    assert not w.is_open
    w.open("Test", 320, 200)
    assert w.is_open
    assert w.size == (320, 200)
    assert w.title == "Test"
    w.close()
    assert not w.is_open
    w.close()  # idempotent


def test_invalid_size_rejected():
    with pytest.raises(WindowError):
        HeadlessWindow().open("x", 0, 10)


def test_poll_returns_and_clears_pushed_events():
    w = HeadlessWindow()
    w.open("t", 10, 10)
    w.push_event(KeyDown(Key.A))
    assert w.poll_events() == [KeyDown(Key.A)]
    assert w.poll_events() == []


def test_resize_updates_size_and_emits_event():
    w = HeadlessWindow()
    w.open("t", 10, 10)
    w.resize(40, 30)
    assert w.size == (40, 30)
    assert w.poll_events() == [WindowResized(40, 30)]


def test_title_setter_and_present_count():
    w = HeadlessWindow()
    w.open("a", 10, 10)
    w.title = "b"
    w.present()
    assert (w.title, w.present_count) == ("b", 1)


def test_operations_on_closed_window_raise():
    w = HeadlessWindow()
    with pytest.raises(WindowError):
        w.poll_events()
    with pytest.raises(WindowError):
        w.present()


def test_factory():
    assert isinstance(create_window("headless"), HeadlessWindow)
    with pytest.raises(ValueError):
        create_window("sdl3")

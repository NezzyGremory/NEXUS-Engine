"""pygame-ce backend: event translation (no display) and a real window on SDL's dummy driver."""

import pygame
import pytest

from engine.platform.events import (
    KeyDown,
    KeyUp,
    MouseButtonDown,
    MouseButtonUp,
    MouseMoved,
    MouseWheel,
    WindowCloseRequested,
    WindowFocusLost,
    WindowResized,
)
from engine.platform.factory import create_window
from engine.platform.keys import Key, MouseButton
from engine.platform.pygame_backend import _KEY_MAP, PygameWindow, translate_event
from engine.platform.window import WindowError


def ev(kind, **attrs):
    return pygame.event.Event(kind, **attrs)


def test_every_engine_key_is_mapped_once():
    assert set(_KEY_MAP.values()) == set(Key)
    assert len(_KEY_MAP) == len(Key)


@pytest.mark.parametrize(
    ("const", "key"),
    [
        (pygame.K_a, Key.A),
        (pygame.K_z, Key.Z),
        (pygame.K_0, Key.NUM_0),
        (pygame.K_RETURN, Key.ENTER),
        (pygame.K_ESCAPE, Key.ESCAPE),
        (pygame.K_LSHIFT, Key.LEFT_SHIFT),
        (pygame.K_F12, Key.F12),
        (pygame.K_UP, Key.UP),
    ],
)
def test_key_translation(const, key):
    assert translate_event(ev(pygame.KEYDOWN, key=const)) == KeyDown(key)
    assert translate_event(ev(pygame.KEYUP, key=const)) == KeyUp(key)


def test_unmapped_key_is_dropped():
    assert translate_event(ev(pygame.KEYDOWN, key=pygame.K_PAUSE)) is None


def test_window_events():
    assert translate_event(ev(pygame.QUIT)) == WindowCloseRequested()
    assert translate_event(ev(pygame.VIDEORESIZE, w=800, h=600)) == WindowResized(800, 600)
    assert translate_event(ev(pygame.WINDOWFOCUSLOST)) == WindowFocusLost()


def test_mouse_events():
    assert translate_event(ev(pygame.MOUSEMOTION, pos=(5, 6), rel=(1, -1))) == MouseMoved(
        5, 6, 1, -1
    )
    down = translate_event(ev(pygame.MOUSEBUTTONDOWN, button=3, pos=(1, 2)))
    assert down == MouseButtonDown(MouseButton.RIGHT, 1, 2)
    up = translate_event(ev(pygame.MOUSEBUTTONUP, button=1, pos=(1, 2)))
    assert up == MouseButtonUp(MouseButton.LEFT, 1, 2)
    assert translate_event(ev(pygame.MOUSEWHEEL, x=0, y=-1)) == MouseWheel(0.0, -1.0)


def test_legacy_wheel_buttons_ignored():
    assert translate_event(ev(pygame.MOUSEBUTTONDOWN, button=4, pos=(0, 0))) is None


def test_unrelated_event_ignored():
    assert translate_event(ev(pygame.USEREVENT)) is None


@pytest.fixture
def window():
    w = PygameWindow()
    yield w
    w.close()


@pytest.mark.integration
def test_window_opens_and_closes(window):
    window.open("NEXUS test", 200, 100)
    assert window.is_open
    assert window.size == (200, 100)
    assert pygame.display.get_caption()[0] == "NEXUS test"
    window.title = "renamed"
    assert pygame.display.get_caption()[0] == "renamed"
    window.present()
    window.close()
    assert not window.is_open
    window.close()


@pytest.mark.integration
def test_window_polls_real_pygame_events(window):
    window.open("t", 100, 100)
    pygame.event.clear()
    pygame.event.post(ev(pygame.KEYDOWN, key=pygame.K_SPACE))
    pygame.event.post(ev(pygame.QUIT))
    events = window.poll_events()
    assert KeyDown(Key.SPACE) in events
    assert WindowCloseRequested() in events


@pytest.mark.integration
def test_open_twice_and_closed_use_raise(window):
    with pytest.raises(WindowError):
        window.poll_events()
    window.open("t", 100, 100)
    with pytest.raises(WindowError):
        window.open("t", 100, 100)


@pytest.mark.integration
def test_invalid_size_raises_window_error(window):
    with pytest.raises(WindowError):
        window.open("t", -5, 10)
    assert not window.is_open


@pytest.mark.integration
def test_factory_creates_pygame_window():
    assert isinstance(create_window("pygame"), PygameWindow)

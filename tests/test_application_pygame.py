"""End-to-end: Application driving the real pygame-ce backend on SDL's dummy video driver."""

import importlib.util
from pathlib import Path

import pygame
import pytest

from engine.core.application import Application
from engine.core.settings import AppConfig
from engine.platform.events import KeyDown
from engine.platform.keys import Key
from engine.platform.pygame_backend import PygameWindow

pytestmark = pytest.mark.integration


def test_application_runs_on_pygame_backend_and_quits_on_close_event():
    class App(Application):
        frames = 0

        def on_update(self, dt):
            self.frames += 1
            if self.frames == 3:
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
            if self.frames == 5:
                assert self.input.is_key_down(Key.SPACE)
                pygame.event.post(pygame.event.Event(pygame.QUIT))

    app = App(AppConfig(backend="pygame", width=160, height=90, target_fps=0))
    pressed = []
    app.bus.subscribe(KeyDown, pressed.append)
    assert isinstance(app.window, PygameWindow)
    app.run(max_frames=100)
    assert pressed == [KeyDown(Key.SPACE)]
    assert app.frames == 5  # QUIT is handled before the next frame's update
    assert not app.window.is_open


def test_window_demo_runs_headless():
    path = Path(__file__).parent.parent / "examples" / "window_demo" / "main.py"
    spec = importlib.util.spec_from_file_location("window_demo", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    app = module.WindowDemo(AppConfig(backend="headless", target_fps=0))
    app.run(max_frames=10)
    assert app.clock.frame_count == 10

"""Application <-> renderer integration."""

import pygame
import pytest

from engine.core.application import Application, ApplicationInitError
from engine.core.settings import AppConfig
from engine.graphics.color import Color
from engine.graphics.headless_renderer import HeadlessRenderer
from engine.graphics.pygame_renderer import PygameRenderer
from engine.graphics.renderer import RendererError, RendererState
from engine.graphics.transform import Transform
from engine.graphics.types import Rect, Vec2
from engine.platform.headless import HeadlessWindow


class Probe(Application):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.log: list[str] = []
        self.render_alphas: list[float] = []

    def on_init(self):
        self.log.append(f"init:{self.renderer.state.name}")

    def on_update(self, dt):
        self.log.append("update")

    def on_render(self, renderer, alpha):
        self.log.append(f"render:{renderer.state.name}")
        self.render_alphas.append(alpha)
        renderer.draw_circle(Transform(position=Vec2(1, 2)), 3, Color(255, 0, 0))

    def on_shutdown(self):
        self.log.append(f"shutdown:{self.renderer.state.name}")


def headless(cls=Probe, **cfg):
    cfg.setdefault("backend", "headless")
    cfg.setdefault("target_fps", 0)
    return cls(AppConfig(**cfg), window=HeadlessWindow())


def test_backend_config_selects_renderer():
    assert isinstance(headless().renderer, HeadlessRenderer)
    assert isinstance(Probe(AppConfig(backend="pygame")).renderer, PygameRenderer)


def test_frame_order_and_renderer_state_in_hooks():
    app = headless()
    app.run(max_frames=2)
    assert app.log == [
        "init:READY",  # renderer initialised before on_init
        "update",
        "render:IN_FRAME",
        "update",
        "render:IN_FRAME",
        "shutdown:READY",  # renderer still alive in on_shutdown
    ]
    assert app.renderer.state is RendererState.SHUT_DOWN


def test_clear_color_applied_before_on_render_and_draws_recorded():
    app = headless(clear_color=Color(9, 8, 7))
    app.run(max_frames=3)
    r = app.renderer
    assert r.frame_count == 3
    assert r.last_clear_color == Color(9, 8, 7)
    assert len(r.last_frame) == 1
    assert r.last_frame[0].radius == 3


def test_window_presented_after_each_rendered_frame():
    app = headless()
    app.run(max_frames=4)
    assert app.window.present_count == 4
    assert app.renderer.frame_count == 4


def test_camera_viewport_matches_window_each_frame():
    app = headless(width=640, height=360)
    app.run(max_frames=1)
    assert app.renderer.camera.viewport == Rect(0, 0, 640, 360)


def test_alpha_passed_to_on_render_is_valid():
    app = headless()
    app.run(max_frames=5)
    assert all(0.0 <= a <= 1.0 for a in app.render_alphas)


def test_no_render_when_quit_requested_before_frame_body():
    from engine.platform.events import WindowCloseRequested

    app = headless()
    app.window.push_event(WindowCloseRequested())
    app.run()
    assert app.renderer.frame_count == 0


def test_render_error_shuts_everything_down_and_reraises():
    class Bad(Probe):
        def on_render(self, renderer, alpha):
            raise ValueError("bad draw")

    app = headless(Bad)
    with pytest.raises(ValueError, match="bad draw"):
        app.run()
    assert app.renderer.state is RendererState.SHUT_DOWN  # shut down even when mid-frame
    assert not app.window.is_open
    assert app.log[-1].startswith("shutdown")


def test_renderer_init_failure_is_wrapped_and_window_closed():
    class Boom(HeadlessRenderer):
        def _initialize(self, window):
            raise RendererError("no gpu")

    app = Probe(
        AppConfig(backend="headless", target_fps=0), window=HeadlessWindow(), renderer=Boom()
    )
    with pytest.raises(ApplicationInitError, match="no gpu"):
        app.run()
    assert "update" not in app.log and not any(e.startswith("init") for e in app.log)
    assert not app.window.is_open


def test_mismatched_window_and_renderer_fails_cleanly():
    app = Probe(AppConfig(backend="pygame", target_fps=0), window=HeadlessWindow())
    with pytest.raises(ApplicationInitError, match="PygameWindow"):
        app.run()
    assert not app.window.is_open
    assert app.renderer.state is RendererState.SHUT_DOWN


def test_injected_renderer_is_used():
    r = HeadlessRenderer()
    app = Probe(AppConfig(backend="headless", target_fps=0), window=HeadlessWindow(), renderer=r)
    assert app.renderer is r
    app.run(max_frames=1)
    assert r.frame_count == 1


def test_default_on_render_is_noop():
    app = Application(AppConfig(backend="headless", target_fps=0), window=HeadlessWindow())
    app.run(max_frames=2)
    assert app.renderer.frame_count == 2


@pytest.mark.integration
def test_end_to_end_pygame_pixels_via_application():
    seen = {}

    class App(Application):
        def on_render(self, renderer, alpha):
            renderer.draw_rect(Transform(), 40, 40, Color(255, 0, 0))

        def on_update(self, dt):
            if self.clock.frame_count == 2:
                # frame 1 has been rendered and presented; inspect the surface
                seen["centre"] = tuple(self.window.surface.get_at((80, 45)))[:3]
                seen["corner"] = tuple(self.window.surface.get_at((1, 1)))[:3]
                self.request_quit()

    app = App(
        AppConfig(backend="pygame", width=160, height=90, target_fps=0, clear_color=Color(0, 0, 40))
    )
    app.run(max_frames=10)
    assert seen == {"centre": (255, 0, 0), "corner": (0, 0, 40)}
    assert app.renderer.state is RendererState.SHUT_DOWN
    assert pygame.display.get_surface() is None  # display torn down

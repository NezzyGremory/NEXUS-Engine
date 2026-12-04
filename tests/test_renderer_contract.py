"""The same lifecycle contract must hold for every renderer backend."""

import pytest

from engine.graphics.camera import Camera2D
from engine.graphics.color import RED, WHITE
from engine.graphics.commands import CircleCommand
from engine.graphics.factory import create_renderer
from engine.graphics.headless_renderer import HeadlessRenderer
from engine.graphics.renderer import Renderer, RendererError, RendererState
from engine.graphics.transform import IDENTITY
from engine.graphics.types import Rect, Vec2
from engine.platform.factory import create_window
from engine.platform.headless import HeadlessWindow


@pytest.fixture(params=["headless", "pygame"])
def backend(request):
    return request.param


@pytest.fixture
def window(backend):
    w = create_window(backend)
    w.open("contract", 320, 200)
    yield w
    w.close()


@pytest.fixture
def renderer(backend):
    r = create_renderer(backend)
    yield r
    r.shutdown()


def test_initial_state(renderer):
    assert renderer.state is RendererState.UNINITIALIZED
    assert isinstance(renderer, Renderer)


def test_full_lifecycle(renderer, window):
    renderer.initialize(window)
    assert renderer.state is RendererState.READY
    renderer.begin_frame()
    assert renderer.state is RendererState.IN_FRAME
    renderer.clear(RED)
    renderer.draw_circle(IDENTITY, 5, WHITE)
    renderer.end_frame()
    assert renderer.state is RendererState.READY
    renderer.shutdown()
    assert renderer.state is RendererState.SHUT_DOWN


def test_many_frames(renderer, window):
    renderer.initialize(window)
    for _ in range(5):
        renderer.begin_frame()
        renderer.clear(RED)
        renderer.end_frame()
    assert renderer.state is RendererState.READY


@pytest.mark.parametrize("operation", ["begin_frame", "end_frame", "clear", "draw"])
def test_operations_before_initialize_rejected(renderer, operation):
    args = {"clear": (RED,), "draw": (CircleCommand(1, RED),)}.get(operation, ())
    with pytest.raises(RendererError):
        getattr(renderer, operation)(*args)


@pytest.mark.parametrize("operation", ["clear", "draw", "end_frame"])
def test_frame_operations_outside_frame_rejected(renderer, window, operation):
    renderer.initialize(window)
    args = {"clear": (RED,), "draw": (CircleCommand(1, RED),)}.get(operation, ())
    with pytest.raises(RendererError):
        getattr(renderer, operation)(*args)


def test_begin_frame_twice_rejected(renderer, window):
    renderer.initialize(window)
    renderer.begin_frame()
    with pytest.raises(RendererError):
        renderer.begin_frame()


def test_initialize_twice_rejected(renderer, window):
    renderer.initialize(window)
    with pytest.raises(RendererError):
        renderer.initialize(window)


def test_initialize_requires_open_window(renderer, backend):
    closed = create_window(backend)
    with pytest.raises(RendererError, match="open"):
        renderer.initialize(closed)


def test_draw_rejects_non_commands(renderer, window):
    renderer.initialize(window)
    renderer.begin_frame()
    with pytest.raises(TypeError):
        renderer.draw("circle")  # type: ignore[arg-type]


def test_shutdown_is_idempotent_and_safe_in_any_state(renderer, window):
    renderer.shutdown()  # never initialised
    assert renderer.state is RendererState.SHUT_DOWN
    renderer.shutdown()


def test_shutdown_mid_frame_allowed(backend, window):
    r = create_renderer(backend)
    r.initialize(window)
    r.begin_frame()
    r.shutdown()
    assert r.state is RendererState.SHUT_DOWN


def test_cannot_reinitialize_after_shutdown(backend, window):
    r = create_renderer(backend)
    r.initialize(window)
    r.shutdown()
    with pytest.raises(RendererError):
        r.initialize(window)


def test_auto_viewport_follows_window_size(renderer, window):
    renderer.initialize(window)
    renderer.begin_frame()
    assert renderer.camera.viewport == Rect(0, 0, 320, 200)
    renderer.end_frame()


def test_auto_viewport_can_be_disabled(renderer, window):
    renderer.auto_viewport = False
    renderer.camera.viewport = Rect(0, 0, 50, 50)
    renderer.initialize(window)
    renderer.begin_frame()
    assert renderer.camera.viewport == Rect(0, 0, 50, 50)


def test_custom_camera_is_used(backend):
    cam = Camera2D(position=Vec2(1, 2))
    assert create_renderer(backend, cam).camera is cam


def test_unknown_backend_rejected():
    with pytest.raises(ValueError):
        create_renderer("vulkan")


def test_pygame_renderer_rejects_foreign_window():
    r = create_renderer("pygame")
    w = HeadlessWindow()
    w.open("x", 10, 10)
    with pytest.raises(RendererError, match="PygameWindow"):
        r.initialize(w)
    assert r.state is RendererState.UNINITIALIZED


def test_headless_renderer_works_with_any_window():
    r = HeadlessRenderer()
    w = HeadlessWindow()
    w.open("x", 10, 10)
    r.initialize(w)
    assert r.state is RendererState.READY

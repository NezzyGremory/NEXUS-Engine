import pytest

from engine.core.application import Application, ApplicationInitError, AppState
from engine.core.settings import AppConfig
from engine.core.time import FrameClock
from engine.platform.events import KeyDown, WindowCloseRequested
from engine.platform.headless import HeadlessWindow
from engine.platform.keys import Key
from engine.platform.window import WindowError


class FakeTime:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


class Recorder(Application):
    """Application that records hook calls into ``calls``."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.calls: list[str] = []
        self.on_update_hook = None

    def on_init(self):
        self.calls.append("init")

    def on_fixed_update(self, dt):
        self.calls.append("fixed")

    def on_update(self, dt):
        self.calls.append("update")
        if self.on_update_hook:
            self.on_update_hook(self)

    def on_shutdown(self):
        self.calls.append("shutdown")


def headless_app(cls=Recorder, **cfg):
    cfg.setdefault("backend", "headless")
    cfg.setdefault("target_fps", 0)
    window = HeadlessWindow()
    app = cls(AppConfig(**cfg), window=window)
    return app, window


def test_config_selects_headless_backend():
    app = Recorder(AppConfig(backend="headless", target_fps=0))
    assert isinstance(app.window, HeadlessWindow)


def test_runs_fixed_number_of_frames_and_shuts_down_cleanly():
    app, window = headless_app()
    app.run(max_frames=3)
    assert app.calls[0] == "init"
    assert app.calls.count("update") == 3
    assert app.calls[-1] == "shutdown"
    assert app.state is AppState.STOPPED
    assert not window.is_open
    assert window.present_count == 3


def test_window_opened_with_config():
    app, window = headless_app(title="Hello", width=320, height=240)
    seen = {}
    app.on_update_hook = lambda a: seen.update(size=window.size, title=window.title)
    app.run(max_frames=1)
    assert seen == {"size": (320, 240), "title": "Hello"}


def test_close_request_stops_loop():
    app, window = headless_app()
    window.push_event(WindowCloseRequested())
    app.run()
    assert app.calls == ["init", "shutdown"]  # stopped before first update
    assert app.state is AppState.STOPPED


def test_quit_from_update_hook():
    app, _ = headless_app()
    app.on_update_hook = lambda a: a.request_quit() if a.clock.frame_count == 4 else None
    app.run()
    assert app.calls.count("update") == 4


def test_input_is_wired_and_reset_each_frame():
    app, window = headless_app()
    observed = []

    def hook(a):
        observed.append((a.input.was_key_pressed(Key.A), a.input.is_key_down(Key.A)))
        if a.clock.frame_count == 1:
            window.push_event(KeyDown(Key.A))

    app.on_update_hook = hook
    app.run(max_frames=3)
    assert observed == [(False, False), (True, True), (False, True)]


def test_events_reach_bus_subscribers():
    app, window = headless_app()
    got = []
    app.bus.subscribe(KeyDown, got.append)
    window.push_event(KeyDown(Key.B))
    app.run(max_frames=1)
    assert got == [KeyDown(Key.B)]


def test_posted_events_are_dispatched_in_frame():
    app, _ = headless_app()
    got = []
    app.bus.subscribe(KeyDown, got.append)
    app.bus.post(KeyDown(Key.C))
    app.run(max_frames=1)
    assert got == [KeyDown(Key.C)]


def test_fixed_update_runs_per_accumulated_time():
    src = FakeTime()
    window = HeadlessWindow()
    clock = FrameClock(fixed_dt=0.1, max_frame_delta=1.0, max_catchup_steps=10, time_source=src)
    app = Recorder(AppConfig(backend="headless", target_fps=0), window=window, clock=clock)
    app.on_update_hook = lambda a: setattr(src, "t", src.t + 0.25)
    app.run(max_frames=5)
    # frame deltas: 0, .25, .25, .25, .25 -> 1.0s total -> 10 fixed steps
    assert app.calls.count("fixed") == 10


def test_fixed_updates_happen_before_update_within_frame():
    src = FakeTime()
    clock = FrameClock(fixed_dt=0.1, max_frame_delta=1.0, time_source=src)
    app = Recorder(
        AppConfig(backend="headless", target_fps=0), window=HeadlessWindow(), clock=clock
    )
    app.on_update_hook = lambda a: setattr(src, "t", src.t + 0.1)
    app.run(max_frames=3)
    assert app.calls == ["init", "update", "fixed", "update", "fixed", "update", "shutdown"]


def test_frame_limiter_sleeps_remaining_budget():
    src = FakeTime()
    sleeps = []
    clock = FrameClock(time_source=src)
    app = Recorder(
        AppConfig(backend="headless", target_fps=50),
        window=HeadlessWindow(),
        clock=clock,
        sleep=sleeps.append,
    )
    app.run(max_frames=3)
    # Fake time never advances, so each non-final frame sleeps the full 20 ms.
    assert sleeps == [pytest.approx(0.02)] * 2


def test_no_sleep_when_limiter_disabled():
    sleeps = []
    app = Recorder(
        AppConfig(backend="headless", target_fps=0), window=HeadlessWindow(), sleep=sleeps.append
    )
    app.run(max_frames=3)
    assert sleeps == []


def test_runtime_error_shuts_down_and_reraises():
    app, window = headless_app()

    def boom(a):
        raise ValueError("game bug")

    app.on_update_hook = boom
    with pytest.raises(ValueError, match="game bug"):
        app.run()
    assert app.calls[-1] == "shutdown"
    assert not window.is_open
    assert app.state is AppState.STOPPED


def test_fixed_update_error_also_shuts_down():
    class Bad(Recorder):
        def on_fixed_update(self, dt):
            raise RuntimeError("physics")

    src = FakeTime()
    clock = FrameClock(fixed_dt=0.1, max_frame_delta=1.0, time_source=src)
    window = HeadlessWindow()
    app = Bad(AppConfig(backend="headless", target_fps=0), window=window, clock=clock)
    app.on_update_hook = lambda a: setattr(src, "t", src.t + 0.2)
    with pytest.raises(RuntimeError, match="physics"):
        app.run(max_frames=5)
    assert "shutdown" in app.calls
    assert not window.is_open


def test_on_init_failure_wrapped_and_cleaned_up():
    class BadInit(Recorder):
        def on_init(self):
            raise RuntimeError("no assets")

    window = HeadlessWindow()
    app = BadInit(AppConfig(backend="headless"), window=window)
    with pytest.raises(ApplicationInitError, match="no assets") as info:
        app.run()
    assert isinstance(info.value.__cause__, RuntimeError)
    assert "shutdown" not in app.calls  # on_shutdown only after successful init
    assert "update" not in app.calls
    assert not window.is_open
    assert app.state is AppState.STOPPED


def test_window_open_failure_wrapped():
    class FailingWindow(HeadlessWindow):
        def open(self, *args, **kwargs):
            raise WindowError("no display")

    app = Recorder(AppConfig(backend="headless"), window=FailingWindow())
    with pytest.raises(ApplicationInitError, match="no display"):
        app.run()
    assert app.calls == []


def test_shutdown_error_is_logged_not_raised():
    class BadShutdown(Recorder):
        def on_shutdown(self):
            raise RuntimeError("cleanup failed")

    window = HeadlessWindow()
    app = BadShutdown(AppConfig(backend="headless", target_fps=0), window=window)
    app.run(max_frames=1)  # must not raise
    assert not window.is_open
    assert app.state is AppState.STOPPED


def test_shutdown_error_does_not_mask_runtime_error():
    class Both(Recorder):
        def on_shutdown(self):
            raise RuntimeError("cleanup failed")

    app = Both(AppConfig(backend="headless", target_fps=0), window=HeadlessWindow())
    app.on_update_hook = lambda a: (_ for _ in ()).throw(ValueError("original"))
    with pytest.raises(ValueError, match="original"):
        app.run()


def test_cannot_run_twice():
    app, _ = headless_app()
    app.run(max_frames=1)
    with pytest.raises(RuntimeError):
        app.run(max_frames=1)


def test_bus_subscriptions_released_after_run():
    app, _ = headless_app()
    app.run(max_frames=1)
    assert app.bus.handler_count(WindowCloseRequested) == 0
    assert app.bus.handler_count(KeyDown) == 0

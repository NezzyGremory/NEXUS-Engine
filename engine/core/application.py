"""Application lifecycle and main loop.

Frame order::

    clock.tick -> input.begin_frame -> poll window events -> dispatch events
      -> (quit requested? stop) -> fixed updates (0..N) -> update
      -> renderer.begin_frame + clear -> on_render -> renderer.end_frame
      -> window.present -> frame limiter

Initialisation order: window.open -> renderer.initialize -> on_init.
Shutdown order: on_shutdown -> renderer.shutdown -> window.close.

Error policy
------------
* Failure during initialisation (window creation, renderer, ``on_init``) is wrapped in
  :class:`ApplicationInitError`; whatever was set up is torn down.
* An exception from ``on_fixed_update``/``on_update``/``on_render`` is logged, the application
  shuts down cleanly, and the original exception is re-raised to the caller
  (fail loudly; never continue with undefined game state).
* An exception from ``on_shutdown`` is logged but never masks an earlier error.
* ``on_shutdown`` runs only if ``on_init`` completed successfully.

The application depends on the abstract :class:`~engine.platform.window.Window`
and :class:`~engine.graphics.renderer.Renderer`, never on pygame; the backend is chosen
via config or injected.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from enum import Enum, auto

from engine.core.event import EventBus
from engine.core.logger import get_logger
from engine.core.settings import AppConfig
from engine.core.time import FrameClock
from engine.graphics.factory import create_renderer
from engine.graphics.renderer import Renderer
from engine.platform.events import WindowCloseRequested
from engine.platform.factory import create_window
from engine.platform.input import Input
from engine.platform.window import Window

_log = get_logger("application")


class ApplicationInitError(RuntimeError):
    """The application could not be initialised."""


class AppState(Enum):
    CREATED = auto()
    RUNNING = auto()
    STOPPED = auto()


class Application:
    """Owns the main loop. Subclass and override the ``on_*`` hooks.

    Collaborators can be injected (tests, custom backends); otherwise they are
    built from ``config``.
    """

    def __init__(
        self,
        config: AppConfig | None = None,
        *,
        window: Window | None = None,
        clock: FrameClock | None = None,
        bus: EventBus | None = None,
        input: Input | None = None,
        renderer: Renderer | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.config = config or AppConfig()
        self.window = window if window is not None else create_window(self.config.backend)
        self.clock = clock or FrameClock(
            fixed_dt=self.config.fixed_dt,
            max_frame_delta=self.config.max_frame_delta,
            max_catchup_steps=self.config.max_catchup_steps,
        )
        self.bus = bus or EventBus()
        self.input = input or Input()
        self.renderer = renderer if renderer is not None else create_renderer(self.config.backend)
        self._sleep = sleep
        self._state = AppState.CREATED
        self._quit_requested = False

    # -- hooks ------------------------------------------------------------
    def on_init(self) -> None:
        """Called once after the window is open, before the first frame."""

    def on_fixed_update(self, dt: float) -> None:
        """Called 0..N times per frame with the constant ``dt``."""

    def on_update(self, dt: float) -> None:
        """Called once per frame with the variable (clamped) delta time."""

    def on_render(self, renderer: Renderer, alpha: float) -> None:
        """Called once per frame between ``begin_frame`` (already cleared) and ``end_frame``.

        ``alpha`` (0..1) is the fixed-step interpolation factor for smooth motion.
        """

    def on_shutdown(self) -> None:
        """Called once while shutting down, after a successful ``on_init``."""

    # -- state ------------------------------------------------------------
    @property
    def state(self) -> AppState:
        return self._state

    @property
    def is_running(self) -> bool:
        return self._state is AppState.RUNNING

    def request_quit(self) -> None:
        """Ask the loop to exit at the next opportunity. Safe from any hook."""
        self._quit_requested = True

    # -- lifecycle --------------------------------------------------------
    def run(self, max_frames: int | None = None) -> None:
        """Initialise, loop until quit (or ``max_frames``), then shut down.

        An application instance can run only once.
        """
        if self._state is not AppState.CREATED:
            raise RuntimeError(f"Application cannot run from state {self._state.name}")
        self._state = AppState.RUNNING
        initialised = self._initialize()
        try:
            self._loop(max_frames)
        except Exception:
            _log.exception("Unhandled error in main loop; shutting down")
            raise
        finally:
            self._shutdown(initialised)

    def _initialize(self) -> bool:
        cfg = self.config
        try:
            self.input.attach(self.bus)
            self.bus.subscribe(WindowCloseRequested, self._on_close_requested)
            self.window.open(cfg.title, cfg.width, cfg.height, cfg.resizable)
            self.renderer.initialize(self.window)
            self.on_init()
        except Exception as exc:
            _log.exception("Application initialisation failed")
            self._teardown_platform()
            self._state = AppState.STOPPED
            raise ApplicationInitError(f"initialisation failed: {exc}") from exc
        _log.info("Application started (%s)", type(self.window).__name__)
        return True

    def _loop(self, max_frames: int | None) -> None:
        clock, cfg = self.clock, self.config
        frame_budget = 1.0 / cfg.target_fps if cfg.target_fps > 0 else 0.0
        frames = 0
        while not self._quit_requested:
            frame_start = clock.now()
            clock.tick()
            self.input.begin_frame()
            for event in self.window.poll_events():
                self.bus.dispatch(event)
            self.bus.dispatch_queued()
            if self._quit_requested:
                break

            while clock.consume_fixed_step():
                self.on_fixed_update(clock.fixed_dt)
            self.on_update(clock.delta_time)

            self.renderer.begin_frame()
            self.renderer.clear(cfg.clear_color)
            self.on_render(self.renderer, clock.alpha)
            self.renderer.end_frame()
            self.window.present()

            frames += 1
            if max_frames is not None and frames >= max_frames:
                break
            if frame_budget:
                remaining = frame_budget - (clock.now() - frame_start)
                if remaining > 0:
                    self._sleep(remaining)

    def _shutdown(self, initialised: bool) -> None:
        if self._state is AppState.STOPPED and not initialised:
            return
        if initialised:
            try:
                self.on_shutdown()
            except Exception:
                _log.exception("Error in on_shutdown (ignored)")
        self._teardown_platform()
        self._state = AppState.STOPPED
        _log.info("Application stopped after %d frames", self.clock.frame_count)

    def _teardown_platform(self) -> None:
        self.renderer.shutdown()
        self.input.detach()
        self.bus.unsubscribe(WindowCloseRequested, self._on_close_requested)
        self.window.close()

    def _on_close_requested(self, event: WindowCloseRequested) -> None:
        _log.info("Window close requested")
        self.request_quit()

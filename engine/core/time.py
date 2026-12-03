"""Frame timing: delta time, fixed-timestep accumulation and frame statistics.

Usage per frame::

    clock.tick()
    while clock.consume_fixed_step():
        fixed_update(clock.fixed_dt)      # physics, deterministic logic
    update(clock.delta_time)              # variable-rate logic
    render(alpha=clock.alpha)             # interpolate between fixed states

The spiral of death
-------------------
With a fixed timestep, each frame must run ``frame_time / fixed_dt`` updates. If
an update costs more than ``fixed_dt`` of real time, every frame falls further
behind, needs *more* updates to catch up, takes even longer, and the simulation
never recovers. A single long stall (window drag, breakpoint, disk hit) triggers
the same effect.

Two independent guards are applied, both configurable:

1. ``max_frame_delta`` clamps the measured frame time, so a stall is treated as
   "a short frame" rather than seconds of owed simulation.
2. ``max_catchup_steps`` caps the accumulator at ``max_catchup_steps * fixed_dt``.
   Any excess is *discarded* (reported via :attr:`FrameClock.dropped_time`), so
   sustained slowness degrades to slow-motion instead of freezing the frame loop.

Discarding time sacrifices wall-clock accuracy of the simulation during overload,
which is the standard trade-off; the alternative is unbounded frame times.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from time import perf_counter

# Absorbs floating-point drift so e.g. a cap of 5*dt always yields exactly 5 steps.
_EPSILON = 1e-9


class FrameClock:
    """Tracks frame delta, fixed-step accumulation and frame statistics.

    ``time_source`` returns seconds as a float and is injectable for tests.
    """

    def __init__(
        self,
        fixed_dt: float = 1.0 / 60.0,
        max_frame_delta: float = 0.25,
        max_catchup_steps: int = 5,
        time_source: Callable[[], float] = perf_counter,
        fps_window: int = 60,
    ) -> None:
        if fixed_dt <= 0:
            raise ValueError("fixed_dt must be > 0")
        if max_frame_delta <= 0:
            raise ValueError("max_frame_delta must be > 0")
        if max_catchup_steps < 1:
            raise ValueError("max_catchup_steps must be >= 1")
        if fps_window < 1:
            raise ValueError("fps_window must be >= 1")
        self.fixed_dt = fixed_dt
        self.max_frame_delta = max_frame_delta
        self.max_catchup_steps = max_catchup_steps
        self._time_source = time_source
        self._samples: deque[float] = deque(maxlen=fps_window)
        self.reset()

    def reset(self) -> None:
        """Forget all timing history. The next :meth:`tick` returns 0."""
        self._last: float | None = None
        self._accumulator = 0.0
        self._delta = 0.0
        self._raw_delta = 0.0
        self._elapsed = 0.0
        self._dropped = 0.0
        self._frame_count = 0
        self._samples.clear()

    def now(self) -> float:
        """Current time from the clock's time source, in seconds."""
        return self._time_source()

    def tick(self) -> float:
        """Advance one frame. Returns the (clamped) delta time in seconds.

        The first tick after construction/reset has a delta of 0 because there
        is no previous frame to measure against.
        """
        now = self._time_source()
        if self._last is None:
            raw = 0.0
        else:
            raw = max(0.0, now - self._last)  # guards against a non-monotonic source
            self._samples.append(raw)
        self._last = now

        delta = min(raw, self.max_frame_delta)
        self._raw_delta = raw
        self._delta = delta
        self._elapsed += delta
        self._frame_count += 1

        self._accumulator += delta
        cap = self.max_catchup_steps * self.fixed_dt
        if self._accumulator > cap + _EPSILON:
            self._dropped += self._accumulator - cap
            self._accumulator = cap
        return delta

    def consume_fixed_step(self) -> bool:
        """Consume one fixed step if enough time has accumulated."""
        if self._accumulator + _EPSILON >= self.fixed_dt:
            self._accumulator = max(0.0, self._accumulator - self.fixed_dt)
            return True
        return False

    # -- read-only state --------------------------------------------------
    @property
    def delta_time(self) -> float:
        """Clamped duration of the last frame, in seconds."""
        return self._delta

    @property
    def raw_delta_time(self) -> float:
        """Measured duration of the last frame before clamping."""
        return self._raw_delta

    @property
    def alpha(self) -> float:
        """Fraction (0..1) of a fixed step left in the accumulator, for interpolation."""
        return min(1.0, self._accumulator / self.fixed_dt)

    @property
    def elapsed(self) -> float:
        """Total simulated time (sum of clamped deltas) since reset."""
        return self._elapsed

    @property
    def frame_count(self) -> int:
        return self._frame_count

    @property
    def dropped_time(self) -> float:
        """Total time discarded by the catch-up cap, in seconds."""
        return self._dropped

    @property
    def average_frame_time(self) -> float:
        """Mean measured frame time over the recent window, in seconds (0 if no data)."""
        return sum(self._samples) / len(self._samples) if self._samples else 0.0

    @property
    def fps(self) -> float:
        """Frames per second averaged over the recent window (0 if no data)."""
        avg = self.average_frame_time
        return 1.0 / avg if avg > 0 else 0.0

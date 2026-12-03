import pytest

from engine.core.time import FrameClock


class FakeTime:
    def __init__(self, start: float = 100.0) -> None:
        self.t = start

    def __call__(self) -> float:
        return self.t

    def advance(self, dt: float) -> None:
        self.t += dt


def make(**kw):
    src = FakeTime()
    return FrameClock(time_source=src, **kw), src


def drain(clock: FrameClock) -> int:
    n = 0
    while clock.consume_fixed_step():
        n += 1
    return n


def test_first_tick_has_zero_delta():
    clock, _ = make()
    assert clock.tick() == 0.0
    assert clock.frame_count == 1
    assert drain(clock) == 0


def test_delta_time_matches_elapsed_real_time():
    clock, src = make()
    clock.tick()
    src.advance(0.01)
    assert clock.tick() == pytest.approx(0.01)
    assert clock.delta_time == pytest.approx(0.01)
    assert clock.raw_delta_time == pytest.approx(0.01)
    assert clock.elapsed == pytest.approx(0.01)


def test_max_frame_delta_clamps_delta_but_not_raw():
    clock, src = make(max_frame_delta=0.1, max_catchup_steps=1000)
    clock.tick()
    src.advance(5.0)
    assert clock.tick() == pytest.approx(0.1)
    assert clock.raw_delta_time == pytest.approx(5.0)
    assert clock.elapsed == pytest.approx(0.1)


def test_fixed_steps_one_per_fixed_dt():
    clock, src = make(fixed_dt=0.1)
    clock.tick()
    src.advance(0.1)
    clock.tick()
    assert drain(clock) == 1
    assert drain(clock) == 0


def test_partial_time_carries_over_between_frames():
    clock, src = make(fixed_dt=0.1)
    clock.tick()
    steps = 0
    for _ in range(10):
        src.advance(0.03)
        clock.tick()
        steps += drain(clock)
    # 0.30 s total -> exactly 3 fixed steps of 0.1
    assert steps == 3


def test_multiple_steps_in_one_slow_frame():
    clock, src = make(fixed_dt=0.1, max_frame_delta=1.0, max_catchup_steps=10)
    clock.tick()
    src.advance(0.35)
    clock.tick()
    assert drain(clock) == 3
    assert clock.alpha == pytest.approx(0.5)


def test_alpha_between_zero_and_one():
    clock, src = make(fixed_dt=0.1)
    clock.tick()
    for dt in (0.03, 0.04, 0.2, 0.01):
        src.advance(dt)
        clock.tick()
        drain(clock)
        assert 0.0 <= clock.alpha < 1.0


def test_alpha_reflects_leftover_fraction():
    clock, src = make(fixed_dt=0.1)
    clock.tick()
    src.advance(0.025)
    clock.tick()
    drain(clock)
    assert clock.alpha == pytest.approx(0.25)


def test_catchup_limit_caps_steps_per_frame():
    clock, src = make(fixed_dt=0.1, max_frame_delta=10.0, max_catchup_steps=5)
    clock.tick()
    src.advance(3.0)  # owes 30 steps
    clock.tick()
    assert drain(clock) == 5


def test_catchup_limit_discards_excess_time_and_reports_it():
    clock, src = make(fixed_dt=0.1, max_frame_delta=10.0, max_catchup_steps=5)
    clock.tick()
    src.advance(3.0)
    clock.tick()
    assert clock.dropped_time == pytest.approx(2.5)
    drain(clock)
    # No backlog left: the next normal frame does not keep paying for the stall.
    src.advance(0.1)
    clock.tick()
    assert drain(clock) == 1


def test_no_spiral_under_sustained_overload():
    """If every frame takes 10 fixed steps' worth, work per frame stays bounded."""
    clock, src = make(fixed_dt=0.01, max_frame_delta=1.0, max_catchup_steps=4)
    clock.tick()
    for _ in range(100):
        src.advance(0.1)
        clock.tick()
        assert drain(clock) == 4
    assert clock.dropped_time > 0


def test_catchup_cap_exact_despite_float_drift():
    clock, src = make(fixed_dt=1 / 60, max_frame_delta=10.0, max_catchup_steps=5)
    clock.tick()
    src.advance(1.0)
    clock.tick()
    assert drain(clock) == 5


def test_no_dropped_time_when_within_limits():
    clock, src = make(fixed_dt=0.1, max_catchup_steps=5)
    clock.tick()
    for _ in range(20):
        src.advance(0.1)
        clock.tick()
        drain(clock)
    assert clock.dropped_time == 0.0


def test_negative_time_jump_is_treated_as_zero():
    clock, src = make()
    clock.tick()
    src.advance(-1.0)
    assert clock.tick() == 0.0


def test_fps_and_average_frame_time():
    clock, src = make()
    assert clock.fps == 0.0
    clock.tick()
    for _ in range(10):
        src.advance(0.02)
        clock.tick()
    assert clock.average_frame_time == pytest.approx(0.02)
    assert clock.fps == pytest.approx(50.0)


def test_fps_uses_sliding_window():
    clock, src = make(fps_window=3)
    clock.tick()
    for dt in (1.0, 0.01, 0.01, 0.01):
        src.advance(dt)
        clock.tick()
    assert clock.average_frame_time == pytest.approx(0.01)


def test_reset_clears_state():
    clock, src = make(fixed_dt=0.1)
    clock.tick()
    src.advance(0.35)
    clock.tick()
    clock.reset()
    assert clock.frame_count == 0
    assert clock.elapsed == 0.0
    assert clock.fps == 0.0
    assert clock.alpha == 0.0
    assert clock.tick() == 0.0
    assert drain(clock) == 0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"fixed_dt": 0},
        {"fixed_dt": -1},
        {"max_frame_delta": 0},
        {"max_catchup_steps": 0},
        {"fps_window": 0},
    ],
)
def test_invalid_configuration_rejected(kwargs):
    with pytest.raises(ValueError):
        FrameClock(**kwargs)


def test_default_time_source_is_monotonic_perf_counter():
    clock = FrameClock()
    clock.tick()
    assert clock.tick() >= 0.0

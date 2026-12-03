import pytest

from engine.core.settings import AppConfig


def test_defaults_valid():
    cfg = AppConfig()
    assert cfg.backend == "pygame"
    assert cfg.fixed_dt == pytest.approx(1 / 60)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"width": 0},
        {"height": -1},
        {"fixed_dt": 0},
        {"max_frame_delta": 0},
        {"max_catchup_steps": 0},
        {"target_fps": -1},
    ],
)
def test_invalid_values_rejected(kwargs):
    with pytest.raises(ValueError):
        AppConfig(**kwargs)

"""Application configuration."""

from __future__ import annotations

from dataclasses import dataclass, field

from engine.graphics.color import Color


@dataclass(slots=True)
class AppConfig:
    """Settings for :class:`engine.core.application.Application`.

    ``target_fps == 0`` disables the software frame limiter.
    """

    title: str = "NEXUS"
    width: int = 1280
    height: int = 720
    resizable: bool = True
    backend: str = "pygame"  # "pygame" or "headless"
    fixed_dt: float = 1.0 / 60.0
    max_frame_delta: float = 0.25
    max_catchup_steps: int = 5
    target_fps: int = 60
    clear_color: Color = field(default_factory=lambda: Color(24, 26, 32))

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("window width and height must be > 0")
        if self.fixed_dt <= 0:
            raise ValueError("fixed_dt must be > 0")
        if self.max_frame_delta <= 0:
            raise ValueError("max_frame_delta must be > 0")
        if self.max_catchup_steps < 1:
            raise ValueError("max_catchup_steps must be >= 1")
        if self.target_fps < 0:
            raise ValueError("target_fps must be >= 0")

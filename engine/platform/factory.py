"""Creates window backends by name, importing heavy backends lazily."""

from __future__ import annotations

from engine.platform.window import Window


def create_window(backend: str = "pygame") -> Window:
    """Return an unopened window for ``backend`` ("pygame" or "headless")."""
    if backend == "headless":
        from engine.platform.headless import HeadlessWindow

        return HeadlessWindow()
    if backend == "pygame":
        from engine.platform.pygame_backend import PygameWindow

        return PygameWindow()
    raise ValueError(f"unknown window backend {backend!r} (expected 'pygame' or 'headless')")

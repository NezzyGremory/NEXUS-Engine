"""Creates renderer backends by name, importing heavy backends lazily."""

from __future__ import annotations

from engine.graphics.camera import Camera2D
from engine.graphics.renderer import Renderer


def create_renderer(backend: str = "pygame", camera: Camera2D | None = None) -> Renderer:
    """Return an uninitialised renderer for ``backend`` ("pygame" or "headless")."""
    if backend == "headless":
        from engine.graphics.headless_renderer import HeadlessRenderer

        return HeadlessRenderer(camera)
    if backend == "pygame":
        from engine.graphics.pygame_renderer import PygameRenderer

        return PygameRenderer(camera)
    raise ValueError(f"unknown renderer backend {backend!r} (expected 'pygame' or 'headless')")

"""2D graphics foundation: colours, transforms, camera, draw commands, renderers.

Only :mod:`engine.graphics.pygame_renderer` touches pygame; import it (or use
:func:`engine.graphics.factory.create_renderer`) only when that backend is needed.
"""

from engine.graphics.camera import Camera2D
from engine.graphics.color import Color
from engine.graphics.commands import (
    CircleCommand,
    DrawCommand,
    LineCommand,
    PolygonCommand,
    RectCommand,
)
from engine.graphics.factory import create_renderer
from engine.graphics.headless_renderer import HeadlessRenderer
from engine.graphics.renderer import Renderer, RendererError, RendererState
from engine.graphics.transform import IDENTITY, Transform
from engine.graphics.types import Rect, Vec2

__all__ = [
    "IDENTITY",
    "Camera2D",
    "CircleCommand",
    "Color",
    "DrawCommand",
    "HeadlessRenderer",
    "LineCommand",
    "PolygonCommand",
    "Rect",
    "RectCommand",
    "Renderer",
    "RendererError",
    "RendererState",
    "Transform",
    "Vec2",
    "create_renderer",
]

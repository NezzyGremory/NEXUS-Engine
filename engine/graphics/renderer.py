"""Renderer contract.

Public methods (``initialize``, ``begin_frame``, ``clear``, ``draw``,
``end_frame``, ``shutdown``) enforce the lifecycle once for every backend and
delegate to the ``_``-prefixed hooks that backends implement::

    UNINITIALIZED --initialize--> READY --begin_frame--> IN_FRAME
                                    ^                       |
                                    +------end_frame--------+
    (any state) --shutdown--> SHUT_DOWN   (terminal, idempotent)

Drawing and clearing are only legal between ``begin_frame`` and ``end_frame``.
Presenting the finished frame to the screen is the *window's* job
(``Window.present``), not the renderer's.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum, auto

from engine.graphics.camera import Camera2D
from engine.graphics.color import Color
from engine.graphics.commands import (
    CircleCommand,
    DrawCommand,
    LineCommand,
    PolygonCommand,
    RectCommand,
)
from engine.graphics.transform import IDENTITY, Transform
from engine.graphics.types import Rect, Vec2
from engine.platform.window import Window


class RendererError(RuntimeError):
    """Raised on renderer misuse or when a backend cannot initialise."""


class RendererState(Enum):
    UNINITIALIZED = auto()
    READY = auto()
    IN_FRAME = auto()
    SHUT_DOWN = auto()


class Renderer(ABC):
    """Base class for rendering backends."""

    def __init__(self, camera: Camera2D | None = None) -> None:
        self.camera = camera or Camera2D()
        #: When True the camera viewport is resized to the window at each begin_frame.
        self.auto_viewport = True
        self._window: Window | None = None
        self._state = RendererState.UNINITIALIZED

    @property
    def state(self) -> RendererState:
        return self._state

    # -- lifecycle ----------------------------------------------------------
    def initialize(self, window: Window) -> None:
        if self._state is not RendererState.UNINITIALIZED:
            raise RendererError(f"initialize() called in state {self._state.name}")
        if not window.is_open:
            raise RendererError("window must be open before initializing the renderer")
        self._initialize(window)
        self._window = window
        self._state = RendererState.READY

    def begin_frame(self) -> None:
        self._require(RendererState.READY, "begin_frame")
        assert self._window is not None
        if self.auto_viewport:
            width, height = self._window.size
            self.camera.viewport = Rect(0, 0, width, height)
        self._begin_frame()
        self._state = RendererState.IN_FRAME

    def clear(self, color: Color) -> None:
        self._require(RendererState.IN_FRAME, "clear")
        self._clear(color)

    def draw(self, command: DrawCommand) -> None:
        self._require(RendererState.IN_FRAME, "draw")
        if not isinstance(command, DrawCommand):
            raise TypeError(f"expected a DrawCommand, got {command!r}")
        self._draw(command)

    def end_frame(self) -> None:
        self._require(RendererState.IN_FRAME, "end_frame")
        self._end_frame()
        self._state = RendererState.READY

    def shutdown(self) -> None:
        """Release backend resources. Safe in any state and when called repeatedly."""
        if self._state is RendererState.SHUT_DOWN:
            return
        was_initialized = self._state is not RendererState.UNINITIALIZED
        self._state = RendererState.SHUT_DOWN
        self._window = None
        if was_initialized:
            self._shutdown()

    # -- convenience builders -----------------------------------------------
    def draw_rect(
        self,
        transform: Transform,
        width: float,
        height: float,
        color: Color,
        *,
        filled: bool = True,
        line_width: int = 1,
    ) -> None:
        self.draw(RectCommand(width, height, color, transform, filled, line_width))

    def draw_circle(
        self,
        transform: Transform,
        radius: float,
        color: Color,
        *,
        filled: bool = True,
        line_width: int = 1,
    ) -> None:
        self.draw(CircleCommand(radius, color, transform, filled, line_width))

    def draw_line(
        self,
        start: Vec2,
        end: Vec2,
        color: Color,
        *,
        line_width: int = 1,
        transform: Transform = IDENTITY,
    ) -> None:
        self.draw(LineCommand(start, end, color, transform, line_width))

    def draw_polygon(
        self,
        points: tuple[Vec2, ...] | list[Vec2],
        color: Color,
        *,
        transform: Transform = IDENTITY,
        filled: bool = True,
        line_width: int = 1,
    ) -> None:
        self.draw(PolygonCommand(tuple(points), color, transform, filled, line_width))

    # -- backend hooks ------------------------------------------------------
    @abstractmethod
    def _initialize(self, window: Window) -> None:
        """Acquire backend resources. Raise :class:`RendererError` on failure."""

    @abstractmethod
    def _begin_frame(self) -> None: ...

    @abstractmethod
    def _clear(self, color: Color) -> None: ...

    @abstractmethod
    def _draw(self, command: DrawCommand) -> None: ...

    @abstractmethod
    def _end_frame(self) -> None: ...

    @abstractmethod
    def _shutdown(self) -> None: ...

    def _require(self, expected: RendererState, operation: str) -> None:
        if self._state is not expected:
            raise RendererError(
                f"{operation}() requires state {expected.name}, renderer is {self._state.name}"
            )

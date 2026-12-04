"""Headless renderer: records commands instead of drawing. For tests and servers."""

from __future__ import annotations

from engine.graphics.color import Color
from engine.graphics.commands import DrawCommand
from engine.graphics.primitives import ScreenShape, resolve
from engine.graphics.renderer import Renderer
from engine.platform.window import Window


class HeadlessRenderer(Renderer):
    """Records every draw command (and its resolved screen-space shape).

    ``last_frame`` / ``last_frame_shapes`` hold the most recently *completed*
    frame; ``commands`` / ``shapes`` hold the frame in progress.
    """

    def __init__(self, camera=None) -> None:
        super().__init__(camera)
        self.commands: list[DrawCommand] = []
        self.shapes: list[ScreenShape] = []
        self.clear_color: Color | None = None
        self.last_frame: tuple[DrawCommand, ...] = ()
        self.last_frame_shapes: tuple[ScreenShape, ...] = ()
        self.last_clear_color: Color | None = None
        self.frame_count = 0
        self.total_draw_calls = 0

    def _initialize(self, window: Window) -> None:
        pass

    def _begin_frame(self) -> None:
        self.commands = []
        self.shapes = []
        self.clear_color = None

    def _clear(self, color: Color) -> None:
        self.clear_color = color

    def _draw(self, command: DrawCommand) -> None:
        self.commands.append(command)
        self.shapes.append(resolve(command, self.camera))
        self.total_draw_calls += 1

    def _end_frame(self) -> None:
        self.last_frame = tuple(self.commands)
        self.last_frame_shapes = tuple(self.shapes)
        self.last_clear_color = self.clear_color
        self.frame_count += 1

    def _shutdown(self) -> None:
        pass

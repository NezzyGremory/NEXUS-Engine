"""Platform events: the engine-side vocabulary every window backend translates into.

These carry no backend types, so everything downstream (input, application,
game code) is independent of pygame-ce.
"""

from __future__ import annotations

from dataclasses import dataclass

from engine.core.event import Event
from engine.platform.keys import Key, MouseButton


@dataclass(frozen=True, slots=True)
class WindowCloseRequested(Event):
    """The user asked to close the window (close button, Alt+F4, ...)."""


@dataclass(frozen=True, slots=True)
class WindowResized(Event):
    width: int
    height: int


@dataclass(frozen=True, slots=True)
class WindowFocusLost(Event):
    """Input state should be reset: key/button release events may never arrive."""


@dataclass(frozen=True, slots=True)
class KeyDown(Event):
    key: Key


@dataclass(frozen=True, slots=True)
class KeyUp(Event):
    key: Key


@dataclass(frozen=True, slots=True)
class MouseMoved(Event):
    x: int
    y: int
    dx: int
    dy: int


@dataclass(frozen=True, slots=True)
class MouseButtonDown(Event):
    button: MouseButton
    x: int
    y: int


@dataclass(frozen=True, slots=True)
class MouseButtonUp(Event):
    button: MouseButton
    x: int
    y: int


@dataclass(frozen=True, slots=True)
class MouseWheel(Event):
    dx: float
    dy: float

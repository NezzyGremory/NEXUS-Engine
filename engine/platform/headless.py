"""Headless window backend: no OS window, fully scriptable. Used by tests and servers."""

from __future__ import annotations

from collections import deque

from engine.core.event import Event
from engine.platform.events import WindowResized
from engine.platform.window import Window, WindowError


class HeadlessWindow(Window):
    """In-memory window. Tests inject events with :meth:`push_event`."""

    def __init__(self) -> None:
        self._open = False
        self._title = ""
        self._size = (0, 0)
        self._pending: deque[Event] = deque()
        self.present_count = 0

    def open(self, title: str, width: int, height: int, resizable: bool = True) -> None:
        if width <= 0 or height <= 0:
            raise WindowError(f"invalid window size {width}x{height}")
        self._open = True
        self._title = title
        self._size = (width, height)

    def close(self) -> None:
        self._open = False
        self._pending.clear()

    @property
    def is_open(self) -> bool:
        return self._open

    @property
    def size(self) -> tuple[int, int]:
        return self._size

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        self._title = value

    def poll_events(self) -> list[Event]:
        if not self._open:
            raise WindowError("poll_events() called on a window that is not open")
        events = list(self._pending)
        self._pending.clear()
        return events

    def present(self) -> None:
        if not self._open:
            raise WindowError("present() called on a window that is not open")
        self.present_count += 1

    # -- test helpers -----------------------------------------------------
    def push_event(self, event: Event) -> None:
        """Queue an event to be returned by the next :meth:`poll_events`."""
        self._pending.append(event)

    def resize(self, width: int, height: int) -> None:
        """Simulate the user resizing the window."""
        self._size = (width, height)
        self.push_event(WindowResized(width, height))

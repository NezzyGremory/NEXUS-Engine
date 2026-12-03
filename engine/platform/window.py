"""Window interface. Backends live in separate modules (pygame, headless)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from engine.core.event import Event


class WindowError(RuntimeError):
    """Raised when a window cannot be opened or is used in an invalid state."""


class Window(ABC):
    """An OS window (or a stand-in) that produces engine events.

    Backends must translate their native events into the engine events from
    :mod:`engine.platform.events` inside :meth:`poll_events`; nothing
    backend-specific may leak out of a backend module.
    """

    @abstractmethod
    def open(self, title: str, width: int, height: int, resizable: bool = True) -> None:
        """Create the window. Raises :class:`WindowError` on failure."""

    @abstractmethod
    def close(self) -> None:
        """Destroy the window. Safe to call when already closed."""

    @property
    @abstractmethod
    def is_open(self) -> bool: ...

    @property
    @abstractmethod
    def size(self) -> tuple[int, int]: ...

    @property
    @abstractmethod
    def title(self) -> str: ...

    @title.setter
    @abstractmethod
    def title(self, value: str) -> None: ...

    @abstractmethod
    def poll_events(self) -> list[Event]:
        """Return (and consume) all pending events, translated to engine events."""

    @abstractmethod
    def present(self) -> None:
        """Show the frame. A no-op where there is nothing to show."""

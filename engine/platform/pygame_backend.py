"""pygame-ce window backend. The only module (with the factory) that imports pygame."""

from __future__ import annotations

import pygame

from engine.core.event import Event
from engine.core.logger import get_logger
from engine.platform.events import (
    KeyDown,
    KeyUp,
    MouseButtonDown,
    MouseButtonUp,
    MouseMoved,
    MouseWheel,
    WindowCloseRequested,
    WindowFocusLost,
    WindowResized,
)
from engine.platform.keys import Key, MouseButton
from engine.platform.window import Window, WindowError

_log = get_logger("platform.pygame")


_SPECIAL_KEY_NAMES = {
    "ENTER": "RETURN",
    "LEFT_SHIFT": "LSHIFT",
    "RIGHT_SHIFT": "RSHIFT",
    "LEFT_CTRL": "LCTRL",
    "RIGHT_CTRL": "RCTRL",
    "LEFT_ALT": "LALT",
    "RIGHT_ALT": "RALT",
}


def _pygame_constant_name(key: Key) -> str:
    if key.name in _SPECIAL_KEY_NAMES:
        return "K_" + _SPECIAL_KEY_NAMES[key.name]
    if key.name.startswith("NUM_"):
        return "K_" + key.name.removeprefix("NUM_")
    if len(key.name) == 1:
        return "K_" + key.name.lower()
    return "K_" + key.name  # UP, SPACE, F1, ...


def _build_key_map() -> dict[int, Key]:
    mapping: dict[int, Key] = {}
    for key in Key:
        name = _pygame_constant_name(key)
        const = getattr(pygame, name, None)
        if const is None:
            raise RuntimeError(f"pygame has no constant {name} for {key}")
        mapping[const] = key
    return mapping


_KEY_MAP = _build_key_map()
# Buttons 4/5 are legacy wheel "buttons"; wheel input arrives via MOUSEWHEEL.
_BUTTON_MAP = {
    1: MouseButton.LEFT,
    2: MouseButton.MIDDLE,
    3: MouseButton.RIGHT,
    6: MouseButton.X1,
    7: MouseButton.X2,
}


def translate_event(event: pygame.event.Event) -> Event | None:
    """Translate one pygame event to an engine event, or None if not relevant."""
    kind = event.type
    if kind == pygame.QUIT:
        return WindowCloseRequested()
    if kind == pygame.VIDEORESIZE:
        return WindowResized(event.w, event.h)
    if kind == pygame.WINDOWFOCUSLOST:
        return WindowFocusLost()
    if kind in (pygame.KEYDOWN, pygame.KEYUP):
        key = _KEY_MAP.get(event.key)
        if key is None:
            return None
        return KeyDown(key) if kind == pygame.KEYDOWN else KeyUp(key)
    if kind == pygame.MOUSEMOTION:
        return MouseMoved(event.pos[0], event.pos[1], event.rel[0], event.rel[1])
    if kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        button = _BUTTON_MAP.get(event.button)
        if button is None:
            return None
        cls = MouseButtonDown if kind == pygame.MOUSEBUTTONDOWN else MouseButtonUp
        return cls(button, event.pos[0], event.pos[1])
    if kind == pygame.MOUSEWHEEL:
        return MouseWheel(float(event.x), float(event.y))
    return None


class PygameWindow(Window):
    """Window backed by ``pygame.display``."""

    def __init__(self) -> None:
        self._surface: pygame.Surface | None = None
        self._title = ""

    def open(self, title: str, width: int, height: int, resizable: bool = True) -> None:
        if self._surface is not None:
            raise WindowError("window is already open")
        try:
            pygame.display.init()
            flags = pygame.RESIZABLE if resizable else 0
            self._surface = pygame.display.set_mode((width, height), flags)
        except (pygame.error, ValueError) as exc:
            pygame.display.quit()
            raise WindowError(f"could not open {width}x{height} window: {exc}") from exc
        self._title = title
        pygame.display.set_caption(title)
        _log.info("Opened %dx%d window (driver: %s)", width, height, pygame.display.get_driver())

    def close(self) -> None:
        if self._surface is not None:
            pygame.display.quit()
            self._surface = None

    @property
    def is_open(self) -> bool:
        return self._surface is not None

    @property
    def surface(self) -> pygame.Surface:
        """The display surface (pygame-specific; used by the pygame renderer)."""
        if self._surface is None:
            raise WindowError("window is not open")
        # Re-query: the surface object can be replaced when the window is resized.
        current = pygame.display.get_surface()
        return current if current is not None else self._surface

    @property
    def size(self) -> tuple[int, int]:
        if self._surface is None:
            return (0, 0)
        return self._surface.get_size()

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        self._title = value
        if self._surface is not None:
            pygame.display.set_caption(value)

    def poll_events(self) -> list[Event]:
        if self._surface is None:
            raise WindowError("poll_events() called on a window that is not open")
        events: list[Event] = []
        for raw in pygame.event.get():
            translated = translate_event(raw)
            if translated is not None:
                events.append(translated)
        return events

    def present(self) -> None:
        if self._surface is None:
            raise WindowError("present() called on a window that is not open")
        pygame.display.flip()

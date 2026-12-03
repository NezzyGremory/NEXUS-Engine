"""Input state tracking, driven purely by engine events (no backend dependency).

Per-frame protocol: call :meth:`Input.begin_frame` once, *before* dispatching
that frame's events. "Pressed"/"released" mean *transitioned during the current
frame*; "down" means currently held.
"""

from __future__ import annotations

from engine.core.event import EventBus, Subscription
from engine.platform.events import (
    KeyDown,
    KeyUp,
    MouseButtonDown,
    MouseButtonUp,
    MouseMoved,
    MouseWheel,
    WindowFocusLost,
)
from engine.platform.keys import Key, MouseButton


class Input:
    """Read-only view of keyboard and mouse state for game code."""

    def __init__(self) -> None:
        self._keys_down: set[Key] = set()
        self._keys_pressed: set[Key] = set()
        self._keys_released: set[Key] = set()
        self._buttons_down: set[MouseButton] = set()
        self._buttons_pressed: set[MouseButton] = set()
        self._buttons_released: set[MouseButton] = set()
        self._mouse_pos = (0, 0)
        self._mouse_delta = (0, 0)
        self._wheel = (0.0, 0.0)
        self._subscriptions: list[Subscription] = []

    # -- wiring -----------------------------------------------------------
    def attach(self, bus: EventBus) -> None:
        """Subscribe to platform events on ``bus``."""
        if self._subscriptions:
            raise RuntimeError("Input is already attached to an event bus")
        for event_type, handler in (
            (KeyDown, self._on_key_down),
            (KeyUp, self._on_key_up),
            (MouseMoved, self._on_mouse_moved),
            (MouseButtonDown, self._on_button_down),
            (MouseButtonUp, self._on_button_up),
            (MouseWheel, self._on_wheel),
            (WindowFocusLost, self._on_focus_lost),
        ):
            self._subscriptions.append(bus.subscribe(event_type, handler))

    def detach(self) -> None:
        for sub in self._subscriptions:
            sub.unsubscribe()
        self._subscriptions.clear()

    def begin_frame(self) -> None:
        """Clear per-frame transitions and accumulators."""
        self._keys_pressed.clear()
        self._keys_released.clear()
        self._buttons_pressed.clear()
        self._buttons_released.clear()
        self._mouse_delta = (0, 0)
        self._wheel = (0.0, 0.0)

    # -- queries ----------------------------------------------------------
    def is_key_down(self, key: Key) -> bool:
        return key in self._keys_down

    def was_key_pressed(self, key: Key) -> bool:
        return key in self._keys_pressed

    def was_key_released(self, key: Key) -> bool:
        return key in self._keys_released

    def is_mouse_button_down(self, button: MouseButton) -> bool:
        return button in self._buttons_down

    def was_mouse_button_pressed(self, button: MouseButton) -> bool:
        return button in self._buttons_pressed

    def was_mouse_button_released(self, button: MouseButton) -> bool:
        return button in self._buttons_released

    @property
    def mouse_position(self) -> tuple[int, int]:
        return self._mouse_pos

    @property
    def mouse_delta(self) -> tuple[int, int]:
        """Mouse movement accumulated during the current frame."""
        return self._mouse_delta

    @property
    def mouse_wheel(self) -> tuple[float, float]:
        """Wheel scroll accumulated during the current frame."""
        return self._wheel

    # -- event handlers ---------------------------------------------------
    def _on_key_down(self, event: KeyDown) -> None:
        if event.key not in self._keys_down:  # ignore OS auto-repeat
            self._keys_down.add(event.key)
            self._keys_pressed.add(event.key)

    def _on_key_up(self, event: KeyUp) -> None:
        if event.key in self._keys_down:
            self._keys_down.discard(event.key)
            self._keys_released.add(event.key)

    def _on_mouse_moved(self, event: MouseMoved) -> None:
        self._mouse_pos = (event.x, event.y)
        self._mouse_delta = (self._mouse_delta[0] + event.dx, self._mouse_delta[1] + event.dy)

    def _on_button_down(self, event: MouseButtonDown) -> None:
        self._mouse_pos = (event.x, event.y)
        if event.button not in self._buttons_down:
            self._buttons_down.add(event.button)
            self._buttons_pressed.add(event.button)

    def _on_button_up(self, event: MouseButtonUp) -> None:
        self._mouse_pos = (event.x, event.y)
        if event.button in self._buttons_down:
            self._buttons_down.discard(event.button)
            self._buttons_released.add(event.button)

    def _on_wheel(self, event: MouseWheel) -> None:
        self._wheel = (self._wheel[0] + event.dx, self._wheel[1] + event.dy)

    def _on_focus_lost(self, event: WindowFocusLost) -> None:
        # Held inputs would otherwise stay "down" forever: report them as released.
        self._keys_released |= self._keys_down
        self._buttons_released |= self._buttons_down
        self._keys_down.clear()
        self._buttons_down.clear()

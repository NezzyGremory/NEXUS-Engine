"""Centralized, backend-independent event system.

Events are small immutable dataclasses deriving from :class:`Event`. Handlers
subscribe to an event *type* and also receive instances of its subclasses, so
subscribing to :class:`Event` observes everything.

Semantics worth knowing:

* Handlers run in subscription order (most-specific type first, then bases).
* A handler that raises is logged and does **not** prevent other handlers from
  running; the exception is not re-raised to the dispatcher.
* Subscribing to or unsubscribing from the bus inside a handler is safe. A
  handler unsubscribed during a dispatch will not be called later in that same
  dispatch; one added during a dispatch first runs on the next event.
* Subscribing the same ``(event_type, handler)`` pair twice raises
  :class:`DuplicateSubscriptionError` instead of silently double-invoking.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from engine.core.logger import get_logger

_log = get_logger("events")


@dataclass(frozen=True, slots=True)
class Event:
    """Base class for all engine events."""


Handler = Callable[[Any], None]


class DuplicateSubscriptionError(ValueError):
    """Raised when the same handler is subscribed twice to the same event type."""


class Subscription:
    """Handle returned by :meth:`EventBus.subscribe`."""

    __slots__ = ("_bus", "active", "event_type", "handler")

    def __init__(self, bus: EventBus, event_type: type[Event], handler: Handler) -> None:
        self._bus = bus
        self.event_type = event_type
        self.handler = handler
        self.active = True

    def unsubscribe(self) -> bool:
        """Remove this subscription. Returns False if it was already removed."""
        return self._bus.unsubscribe(self.event_type, self.handler)


class EventBus:
    """Dispatches events to subscribed handlers. Not thread-safe."""

    def __init__(self) -> None:
        self._subscriptions: dict[type[Event], list[Subscription]] = {}
        self._queue: deque[Event] = deque()

    # -- subscription -----------------------------------------------------
    def subscribe(self, event_type: type[Event], handler: Handler) -> Subscription:
        if not (isinstance(event_type, type) and issubclass(event_type, Event)):
            raise TypeError(f"event_type must be a subclass of Event, got {event_type!r}")
        if not callable(handler):
            raise TypeError(f"handler must be callable, got {handler!r}")
        subs = self._subscriptions.setdefault(event_type, [])
        if any(s.handler == handler for s in subs):
            raise DuplicateSubscriptionError(
                f"{handler!r} is already subscribed to {event_type.__name__}"
            )
        sub = Subscription(self, event_type, handler)
        subs.append(sub)
        return sub

    def unsubscribe(self, event_type: type[Event], handler: Handler) -> bool:
        subs = self._subscriptions.get(event_type)
        if not subs:
            return False
        for index, sub in enumerate(subs):
            if sub.handler == handler:
                sub.active = False
                # Replace rather than mutate: running dispatches iterate a snapshot.
                remaining = subs[:index] + subs[index + 1 :]
                if remaining:
                    self._subscriptions[event_type] = remaining
                else:
                    del self._subscriptions[event_type]
                return True
        return False

    def is_subscribed(self, event_type: type[Event], handler: Handler) -> bool:
        return any(s.handler == handler for s in self._subscriptions.get(event_type, ()))

    def handler_count(self, event_type: type[Event]) -> int:
        """Number of handlers registered for exactly ``event_type``."""
        return len(self._subscriptions.get(event_type, ()))

    def clear(self) -> None:
        """Remove every subscription and discard queued events."""
        for subs in self._subscriptions.values():
            for sub in subs:
                sub.active = False
        self._subscriptions.clear()
        self._queue.clear()

    # -- dispatch ---------------------------------------------------------
    def dispatch(self, event: Event) -> int:
        """Deliver ``event`` immediately. Returns the number of handlers invoked."""
        if not isinstance(event, Event):
            raise TypeError(f"expected an Event instance, got {event!r}")
        targets: list[Subscription] = []
        for cls in type(event).__mro__:
            subs = self._subscriptions.get(cls)  # type: ignore[call-overload]
            if subs:
                targets.extend(subs)
        called = 0
        for sub in targets:
            if not sub.active:
                continue
            called += 1
            try:
                sub.handler(event)
            except Exception:
                _log.exception("Unhandled error in %r handling %r", sub.handler, event)
        return called

    def post(self, event: Event) -> None:
        """Queue ``event`` for delivery on the next :meth:`dispatch_queued`."""
        if not isinstance(event, Event):
            raise TypeError(f"expected an Event instance, got {event!r}")
        self._queue.append(event)

    def dispatch_queued(self) -> int:
        """Deliver events queued *before* this call, in FIFO order.

        Events posted by handlers during this call wait for the next call, so a
        handler that re-posts its own event cannot cause an endless loop.
        Returns the number of events delivered.
        """
        count = len(self._queue)
        for _ in range(count):
            self.dispatch(self._queue.popleft())
        return count

    @property
    def queued_count(self) -> int:
        return len(self._queue)

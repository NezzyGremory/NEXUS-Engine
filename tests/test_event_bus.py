from dataclasses import dataclass

import pytest

from engine.core.event import DuplicateSubscriptionError, Event, EventBus


@dataclass(frozen=True, slots=True)
class Ping(Event):
    value: int = 0


@dataclass(frozen=True, slots=True)
class SpecialPing(Ping):
    pass


@dataclass(frozen=True, slots=True)
class Other(Event):
    pass


def test_dispatch_calls_subscribed_handler_with_event():
    bus, got = EventBus(), []
    bus.subscribe(Ping, got.append)
    assert bus.dispatch(Ping(5)) == 1
    assert got == [Ping(5)]


def test_dispatch_without_subscribers_returns_zero():
    assert EventBus().dispatch(Ping()) == 0


def test_handlers_only_receive_their_event_type():
    bus, got = EventBus(), []
    bus.subscribe(Ping, got.append)
    bus.dispatch(Other())
    assert got == []


def test_handlers_run_in_subscription_order():
    bus, order = EventBus(), []
    bus.subscribe(Ping, lambda e: order.append("a"))
    bus.subscribe(Ping, lambda e: order.append("b"))
    bus.subscribe(Ping, lambda e: order.append("c"))
    bus.dispatch(Ping())
    assert order == ["a", "b", "c"]


def test_base_class_subscription_receives_subclass_events():
    bus, order = EventBus(), []
    bus.subscribe(Ping, lambda e: order.append("ping"))
    bus.subscribe(Event, lambda e: order.append("any"))
    bus.subscribe(SpecialPing, lambda e: order.append("special"))
    bus.dispatch(SpecialPing())
    assert order == ["special", "ping", "any"]


def test_subclass_subscription_does_not_receive_base_events():
    bus, got = EventBus(), []
    bus.subscribe(SpecialPing, got.append)
    bus.dispatch(Ping())
    assert got == []


def test_unsubscribe_stops_delivery():
    bus, got = EventBus(), []
    bus.subscribe(Ping, got.append)
    assert bus.unsubscribe(Ping, got.append) is True
    bus.dispatch(Ping())
    assert got == []


def test_unsubscribe_unknown_returns_false():
    bus = EventBus()
    assert bus.unsubscribe(Ping, print) is False
    bus.subscribe(Ping, lambda e: None)
    assert bus.unsubscribe(Ping, print) is False


def test_subscription_handle_unsubscribe():
    bus, got = EventBus(), []
    sub = bus.subscribe(Ping, got.append)
    assert sub.active
    assert sub.unsubscribe() is True
    assert not sub.active
    assert sub.unsubscribe() is False
    bus.dispatch(Ping())
    assert got == []


def test_duplicate_subscription_rejected():
    bus = EventBus()

    def handler(e):
        pass

    bus.subscribe(Ping, handler)
    with pytest.raises(DuplicateSubscriptionError):
        bus.subscribe(Ping, handler)
    assert bus.handler_count(Ping) == 1


def test_duplicate_detected_for_bound_methods():
    class Listener:
        def on_ping(self, e):
            pass

    bus, listener = EventBus(), Listener()
    bus.subscribe(Ping, listener.on_ping)
    with pytest.raises(DuplicateSubscriptionError):
        bus.subscribe(Ping, listener.on_ping)


def test_same_handler_may_subscribe_to_different_types():
    bus, got = EventBus(), []
    bus.subscribe(Ping, got.append)
    bus.subscribe(Other, got.append)
    bus.dispatch(Ping())
    bus.dispatch(Other())
    assert len(got) == 2


def test_can_resubscribe_after_unsubscribe():
    bus, got = EventBus(), []
    bus.subscribe(Ping, got.append)
    bus.unsubscribe(Ping, got.append)
    bus.subscribe(Ping, got.append)
    bus.dispatch(Ping())
    assert len(got) == 1


def test_failing_handler_does_not_block_others(caplog):
    bus, got = EventBus(), []

    def bad(e):
        raise RuntimeError("boom")

    bus.subscribe(Ping, bad)
    bus.subscribe(Ping, got.append)
    assert bus.dispatch(Ping()) == 2
    assert len(got) == 1


def test_unsubscribe_during_dispatch_skips_removed_handler():
    bus, got = EventBus(), []

    def second(e):
        got.append("second")

    def first(e):
        got.append("first")
        bus.unsubscribe(Ping, second)

    bus.subscribe(Ping, first)
    bus.subscribe(Ping, second)
    bus.dispatch(Ping())
    assert got == ["first"]


def test_subscribe_during_dispatch_takes_effect_next_event():
    bus, got = EventBus(), []

    def late(e):
        got.append("late")

    def first(e):
        got.append("first")
        if not bus.is_subscribed(Ping, late):
            bus.subscribe(Ping, late)

    bus.subscribe(Ping, first)
    bus.dispatch(Ping())
    assert got == ["first"]
    bus.dispatch(Ping())
    assert got == ["first", "first", "late"]


def test_self_unsubscribe_during_dispatch():
    bus, got = EventBus(), []

    def once(e):
        got.append(e)
        bus.unsubscribe(Ping, once)

    bus.subscribe(Ping, once)
    bus.dispatch(Ping())
    bus.dispatch(Ping())
    assert len(got) == 1


def test_post_defers_until_dispatch_queued():
    bus, got = EventBus(), []
    bus.subscribe(Ping, got.append)
    bus.post(Ping(1))
    bus.post(Ping(2))
    assert got == []
    assert bus.queued_count == 2
    assert bus.dispatch_queued() == 2
    assert got == [Ping(1), Ping(2)]
    assert bus.queued_count == 0


def test_events_posted_by_handlers_wait_for_next_flush():
    bus, got = EventBus(), []

    def repost(e):
        got.append(e.value)
        bus.post(Ping(e.value + 1))

    bus.subscribe(Ping, repost)
    bus.post(Ping(0))
    assert bus.dispatch_queued() == 1
    assert got == [0]
    assert bus.dispatch_queued() == 1
    assert got == [0, 1]


def test_clear_removes_subscriptions_and_queue():
    bus, got = EventBus(), []
    sub = bus.subscribe(Ping, got.append)
    bus.post(Ping())
    bus.clear()
    assert not sub.active
    assert bus.queued_count == 0
    bus.dispatch(Ping())
    assert got == []


def test_type_validation():
    bus = EventBus()
    with pytest.raises(TypeError):
        bus.subscribe(int, print)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        bus.subscribe(Ping, "nope")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        bus.dispatch("ping")  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        bus.post("ping")  # type: ignore[arg-type]


def test_events_are_immutable():
    with pytest.raises(AttributeError):
        Ping(1).value = 2  # type: ignore[misc]

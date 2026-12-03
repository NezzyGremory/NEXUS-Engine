# ADR 0003: Event bus semantics

**Status:** Accepted (Milestone 1)

## Decision
A single `EventBus` instance (injected, not global) with typed immutable events.
- Subscribe by event class; subclass events are delivered to base-class subscribers.
- Duplicate `(type, handler)` subscription raises `DuplicateSubscriptionError`
  (a silent no-op would hide bugs; double invocation would be worse).
- Handler exceptions are logged and isolated so one faulty listener cannot break others.
- `dispatch` is immediate; `post` + `dispatch_queued` defers. Events posted during a flush
  wait for the next flush (no unbounded loops).
- Unsubscribing during dispatch is honoured immediately; subscribing takes effect next event.

## Trade-offs
Swallowing handler errors favours engine robustness over fail-fast. Application hooks
(`on_update`, etc.) are *not* swallowed - they fail loudly (see ADR 0005).
The bus is not thread-safe; the engine is single-threaded for now.

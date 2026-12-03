# ADR 0005: Platform abstraction and application lifecycle

**Status:** Accepted (Milestone 1)

## Decisions
- `Window` is an abstract interface; backends (`pygame_backend`, `headless`) translate
  native events into engine events (`engine.platform.events`) inside `poll_events()`.
  Only `pygame_backend.py` imports pygame; `factory.py` imports it lazily, so headless
  use never loads pygame.
- `Input` is *not* an abstract class: it is a concrete state tracker fed by engine
  events, so it is backend-independent by construction and testable without a window.
  Per-frame "pressed/released" transitions are cleared by `begin_frame()`.
  `WindowFocusLost` releases all held inputs to avoid stuck keys.
- `Application` receives its collaborators (window, clock, bus, input, sleep) by
  injection, defaulting to ones built from `AppConfig`. It is the composition root in
  `engine.core` and depends only on the `Window` interface.
- Frame order: tick -> input.begin_frame -> poll+dispatch events -> quit check ->
  fixed updates -> update -> present -> frame limiter.
- Error policy: init failures -> `ApplicationInitError` + teardown; update errors ->
  logged, clean shutdown, original exception re-raised; `on_shutdown` errors logged,
  never masking earlier errors; `on_shutdown` only runs after successful `on_init`.
- An `Application` instance runs once.

## Consequences
`engine.core.application` imports `engine.platform` (interfaces + factory), a mild
inversion of the "core is lowest layer" rule; documented in the architecture overview.

# Changelog

## [Unreleased]

### Milestone 1 - Platform foundation
- `engine.core.event`: `EventBus` with typed events, duplicate-subscription protection,
  deferred queue, safe re-entrant (un)subscription.
- `engine.core.time`: `FrameClock` with delta time, fixed-step accumulator, interpolation
  alpha, FPS/frame-time stats, max frame delta and max catch-up (spiral-of-death guard).
- `engine.platform`: `Window` interface, pygame-ce and headless backends, engine event
  vocabulary, key/button enums, `Input` state tracker, backend factory.
- `engine.core.settings.AppConfig`, `engine.core.application.Application` (lifecycle,
  main loop, error handling, injectable collaborators).
- `examples/window_demo`: runnable window/input/FPS demo.
- Ruff lint+format configuration; editable install verified.
- ADRs 0003-0005.

### Milestone 0 - Project foundation

### Added
- Project skeleton, `pyproject.toml`, pytest configuration.
- `engine.core.logger` (namespaced logging, file/console/custom handlers).
- Environment smoke tests (pygame-ce, pymunk, imgui-bundle).
- README, architecture overview, roadmap, ADRs 0001-0002.

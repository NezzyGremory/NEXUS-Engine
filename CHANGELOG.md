# Changelog

## [Unreleased]

### Milestone 2 - Graphics foundation
- `engine.graphics`: `Vec2`, `Rect`, validated `Color`, immutable `Transform`, `Camera2D`
  (position, zoom, viewport, world<->screen), immutable draw commands (rect, circle, line,
  polygon), pure `resolve()` and clipping, `Renderer` contract with enforced lifecycle,
  `HeadlessRenderer` (records commands and resolved shapes), `PygameRenderer`
  (culling, huge-coordinate clipping, translucency).
- `Application`: injectable `renderer`, `on_render(renderer, alpha)` hook,
  `AppConfig.clear_color`; init/shutdown order extended (ADR 0006).
- `PygameWindow.surface` for the pygame renderer.
- `examples/graphics_demo`: primitives, transforms, camera pan/zoom, mouse -> world.
- Tests: colour, transform, camera, clipping, primitives, renderer contract (both backends),
  headless and pygame renderer (pixel checks), application integration, architecture
  boundaries and import-cycle checks.
- ADR 0006.
- Found and guarded: pygame-ce hangs on polygon/line/circle coordinates around 1e9.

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

# ADR 0006: Graphics architecture (commands, coordinate conventions, renderer lifecycle)

**Status:** Accepted (Milestone 2)

## Decisions

**1. Command-based rendering with a single resolve step.**
Callers (or the `Renderer.draw_*` helpers) create immutable world-space `DrawCommand`s.
`engine.graphics.primitives.resolve(command, camera)` applies the transform and camera
once and returns screen-space shapes (`ScreenPolygon/Circle/Line`). Backends only
rasterize those shapes, so they contain no camera/transform maths and every backend
sees identical geometry. The headless renderer records both the commands and the
resolved shapes, so camera integration is testable without a window.
*Rejected:* backends receiving transform+camera and doing the maths themselves
(duplicated logic, untestable without a display).

**2. Coordinate conventions.**
World space is **y-up** with **counter-clockwise, radian** rotation; screen space is
pixels, origin top-left, y-down. y-up matches pymunk (Milestone 4), so physics
positions can be used without flipping. The camera performs the flip.
`Transform` order is scale -> rotate -> translate. Rectangles and circles are centred on
their local origin so rotation pivots about the centre.

**3. Lifecycle enforced once in the `Renderer` base class.**
Public methods check state (`UNINITIALIZED -> READY <-> IN_FRAME`, `SHUT_DOWN`
terminal) and delegate to backend `_hooks`. Misuse (draw outside a frame, double
begin, ...) fails identically on every backend. `shutdown()` is idempotent and legal in
any state, including mid-frame after an error. Presenting is the window's job
(`Window.present`), not the renderer's.

**4. Application integration (minimal change to Milestone 1).**
`Application` gains an injectable `renderer` (default from `config.backend` via
`create_renderer`), an `on_render(renderer, alpha)` hook and `AppConfig.clear_color`.
Order: init = window.open -> renderer.initialize -> on_init; frame = ... update ->
begin_frame -> clear -> on_render -> end_frame -> present; shutdown = on_shutdown ->
renderer.shutdown -> window.close. Errors follow the existing policy (ADR 0005); a
render error shuts the renderer down even when it happened mid-frame. Existing hooks and
tests are unchanged.

**5. Dependency boundaries (enforced by `tests/test_architecture.py`).**
Only `platform/pygame_backend.py` and `graphics/pygame_renderer.py` import pygame; they
are imported lazily by factories, so a headless run never loads pygame. The graphics core
does not import those modules or `engine.core.application`.

**6. The pygame renderer is defensive about huge coordinates.**
Measured on pygame-ce 2.5.8: `draw.polygon/line/circle` with coordinates around 1e9
effectively never return. Extreme zoom can produce such coordinates, and one hung frame
freezes the engine, so the renderer culls off-screen shapes, clips geometry beyond
100,000 px (`graphics/clipping.py`, pure and unit-tested), and handles huge circles
specially (see limitations).

**7. Translucency.** `pygame.draw` ignores alpha, so shapes with alpha < 255 are drawn
on a temporary per-pixel-alpha layer covering their visible bounds, then blitted.

## Limitations / trade-offs
- Circles scale by the larger axis scale; non-uniform scale does not make ellipses.
- Circles with radius > 100,000 px (or centre beyond that) are drawn only if filled and
  covering the whole screen; otherwise skipped with a single warning.
- Clipping a *concave* filled polygon with Sutherland-Hodgman can add edges along the
  clip box; the box is larger than the screen so they are not visible.
- Outline joins between clipped polygon edges are not mitred (only for >100,000 px shapes).
- Line width is in screen pixels, not world units, and is an integer.
- Pure-Python resolve per command: fine for hundreds to low thousands of shapes
  per frame; batching/caching are deferred until profiled (Milestone 7).
- Rotation uses radians; degree helpers are not provided.

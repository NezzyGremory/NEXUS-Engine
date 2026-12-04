# Architecture Overview

## Layers (dependencies point downward only)

```
editor/            Editor app (Dear ImGui). Uses engine; engine never imports it.
engine/runtime/    Game runner / exported-project entry point
engine/scripting/  Script lifecycle, entity API
engine/scene/      Scene, hierarchy, JSON serializer
engine/ecs/        Entities, components, registry, systems
engine/physics  engine/animation  engine/audio  engine/graphics   (subsystems)
engine/resources/  Asset manager, cache, handles
engine/platform/   Window, input, filesystem  (interfaces + pygame-ce backend)
engine/core/       Logger, settings, events, time, application loop
```

## Key rules

1. **Backends behind interfaces.** `platform`, `graphics`, `physics` define abstract
   interfaces; pygame-ce and pymunk implementations live in separate modules. ECS
   components hold plain data and never reference pygame/pymunk types.
2. **Runtime is editor-independent.** Scenes load and run headlessly; the editor is
   just another client of `engine/`.
3. **Explicit lifecycle.** Resources and subsystems have explicit init/shutdown.
4. **Dependency injection over globals.** Subsystems receive collaborators in
   constructors; only the logger is a module-level facility.
5. **No speculative generality.** The ECS starts simple and is optimized only after
   profiling.

## Current state (Milestone 2)

Implemented and tested:

| Module | Purpose |
|---|---|
| `engine.core.logger` | Namespaced logging |
| `engine.core.event` | `Event`, `EventBus` (ADR 0003) |
| `engine.core.time` | `FrameClock`: delta, fixed-step accumulator, alpha, FPS (ADR 0004) |
| `engine.core.settings` | `AppConfig` |
| `engine.core.application` | `Application` lifecycle/main loop (ADR 0005) |
| `engine.platform.window` / `headless` / `pygame_backend` / `factory` | Window interface and backends |
| `engine.platform.events` / `keys` / `input` | Backend-independent events, key enums, input state |

| `engine.graphics.types` / `color` / `transform` / `camera` | `Vec2`, `Rect`, validated `Color`, `Transform`, `Camera2D` (world y-up <-> screen y-down) |
| `engine.graphics.commands` / `primitives` / `clipping` | Immutable draw commands; world -> screen resolve; pure clipping |
| `engine.graphics.renderer` / `headless_renderer` / `pygame_renderer` / `factory` | Renderer contract + lifecycle, recording headless backend, pygame-ce backend (ADR 0006) |

Frame flow:

```
Window.poll_events() --engine events--> EventBus.dispatch --> Input / Application / game code
FrameClock.tick() --> fixed updates (0..N) --> update(dt)
  --> Renderer.begin_frame/clear --> on_render(renderer, alpha) --> Renderer.end_frame
  --> Window.present()

draw_* helpers --> DrawCommand (world space) --> resolve(command, camera) --> ScreenShape --> backend
```

Dependency boundaries (checked by `tests/test_architecture.py`): pygame is imported only
by `platform/pygame_backend.py` and `graphics/pygame_renderer.py`; both are loaded lazily
by factories. A headless `Application` run never imports pygame.

Note: `engine.core.application` is the composition root and depends on the abstract
`engine.platform` interfaces; `engine.platform` depends on `engine.core.event`. There is
no module-level cycle. ECS, scenes, physics, animation, audio and scripting are still
empty packages. Not yet implemented in graphics: textures, sprites, sprite batching and
layers/draw ordering beyond submission order (Milestone 2 delivered primitives only).

## Deviations from the proposed layout

- Python package is `engine`; the `nexus` import used in the scripting example
  (`from nexus import Script`) will be a thin facade added in Milestone 5
  (see ADR 0002).
- `examples/graphics_demo/` (Milestone 2) and `examples/window_demo/` (Milestone 1) added (the `basic_2d_game` slot is reserved
  for the final example).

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

## Current state (Milestone 0)

Implemented: `engine.core.logger`. All other packages are empty placeholders
(`__init__.py` only) reserving the planned structure.

## Deviations from the proposed layout

- Python package is `engine`; the `nexus` import used in the scripting example
  (`from nexus import Script`) will be a thin facade added in Milestone 5
  (see ADR 0002).

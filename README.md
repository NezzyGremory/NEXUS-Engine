<div align="center">

<img src="docs/assets/banner.svg" alt="NEXUS Engine - a 2D game engine, built from scratch in Python" width="100%">

<br>

![Python](https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-0078D4?logo=windows&logoColor=white)
![Backend](https://img.shields.io/badge/backend-pygame--ce%20%2B%20pymunk-2ec4b6)
![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)
![Lint](https://img.shields.io/badge/lint-ruff-D7FF64?logo=ruff&logoColor=black)
![Status](https://img.shields.io/badge/status-Milestone%202%20complete-ffd166)

**An engine with a real internal architecture, not a wrapper with a new name.**<br>
Modular, testable, headless-capable, and grown one verified milestone at a time.

[Quick start](#-quick-start) ·
[Demos](#-demos) ·
[Architecture](#-architecture) ·
[Roadmap](#-roadmap) ·
[Docs](#-documentation)

</div>

---

## Why NEXUS?

- **Backends behind interfaces.** Window, input and rendering are abstract contracts.
  pygame-ce is just the first implementation; nothing outside the backend modules imports it.
- **Runs without a screen.** A full `Application` (events, time, update, render) runs on a headless
  backend that records every draw command, so game logic and rendering are unit-testable in CI.
- **Deterministic by design.** Fixed-timestep updates with a clamped frame delta and a capped
  catch-up, so a lag spike can never spiral the loop into a freeze ([ADR 0004](docs/adr/0004-fixed-timestep-and-spiral-of-death.md)).
- **Tested boundaries.** The test suite checks that pygame is imported only by the two backend
  modules, that there are no circular imports, and that a headless run never loads pygame.
- **Honest status.** The table below lists what exists today and what does not.

## What works today

| Area | Status | Highlights |
|---|:---:|---|
| Event system | ✅ | Typed events, no duplicate subscriptions, deferred queue, re-entrancy safe |
| Time | ✅ | Delta time, fixed-step accumulator, interpolation alpha, FPS, spiral-of-death guard |
| Window and input | ✅ | pygame-ce and headless windows, keyboard / mouse / wheel state, focus-loss safe |
| Application loop | ✅ | Init, main loop, clean shutdown, error policy, injectable collaborators |
| Graphics foundation | ✅ | Colour, transform, 2D camera, rect / circle / line / polygon, alpha blending |
| Renderers | ✅ | pygame-ce renderer and a headless recording renderer |
| Textures and sprites | 🚧 | Planned (needs the resource manager) |
| ECS and scenes | 🚧 | Milestone 3 |
| Physics, animation, audio | 🚧 | Milestone 4 |
| Python scripting API | 🚧 | Milestone 5 |
| Editor (Dear ImGui) | 🚧 | Milestone 6 |
| Packaging and example game | 🚧 | Milestone 7 |

## ⚡ Quick start

```powershell
git clone <your-repo-url> nexus-engine
cd nexus-engine
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev,editor]"
.\.venv\Scripts\python -m pytest
```

A complete program, using only the public API:

```python
from engine.core.application import Application
from engine.core.settings import AppConfig
from engine.graphics import Color, Transform, Vec2
from engine.platform.keys import Key


class Hello(Application):
    def on_update(self, dt: float) -> None:
        if self.input.was_key_pressed(Key.ESCAPE):
            self.request_quit()

    def on_render(self, renderer, alpha: float) -> None:
        spin = Transform(position=Vec2(0, 0), rotation=self.clock.elapsed)
        renderer.draw_rect(spin, 120, 120, Color.from_hex("#f08a24"))


Hello(AppConfig(title="Hello NEXUS")).run()
```

Pass `AppConfig(backend="headless")` to run the same program with no window.

## 🎮 Demos

```powershell
# Primitives, transforms and a 2D camera
.\.venv\Scripts\python examples/graphics_demo/main.py

# Window, keyboard and mouse input, FPS readout
.\.venv\Scripts\python examples/window_demo/main.py

# Either demo without a window
.\.venv\Scripts\python examples/graphics_demo/main.py --headless --frames 120
```

**Graphics demo controls**

| Key | Action |
|---|---|
| Arrow keys | Move the camera |
| `Q` / `E` or mouse wheel | Zoom out / in |
| `W` `A` `S` `D` | Move the blue square |
| `Space` | Pause the animation |
| `R` | Reset the camera |
| `Esc` | Quit |

The translucent circle follows your mouse in **world** space (`screen_to_world`).

## 🏗 Architecture

<div align="center">
<img src="docs/assets/frame-loop.svg" alt="One frame of the NEXUS main loop" width="100%">
</div>

```mermaid
flowchart TB
    subgraph app [Game code]
        G[Application subclass<br/>on_update / on_render]
    end
    subgraph eng [engine/]
        CORE[core<br/>events, time, settings, application]
        GFX[graphics<br/>color, transform, camera,<br/>commands, renderer]
        PLAT[platform<br/>window, input, events]
    end
    subgraph back [Backends]
        PG[pygame-ce<br/>window + renderer]
        HL[headless<br/>window + renderer]
    end
    G --> CORE
    CORE --> GFX
    CORE --> PLAT
    GFX -. interface .-> PG
    GFX -. interface .-> HL
    PLAT -. interface .-> PG
    PLAT -. interface .-> HL
```

Rendering is **command based**: `draw_*` builds an immutable world-space command, one
`resolve()` step applies transform and camera, and the backend only rasterizes ready-made
screen shapes. World space is **y-up** (matching pymunk), screen space is y-down
([ADR 0006](docs/adr/0006-graphics-architecture.md)).

<details>
<summary><b>Project layout</b></summary>

```text
nexus-engine/
├── engine/            runtime library (never imports the editor)
│   ├── core/          event bus, frame clock, settings, application loop, logging
│   ├── platform/      window / input interfaces, pygame and headless backends
│   ├── graphics/      color, transform, camera, commands, renderers
│   └── ...            ecs, scene, resources, physics, animation, audio,
│                      scripting, runtime  (reserved for later milestones)
├── editor/            editor application (planned)
├── examples/          window_demo, graphics_demo
├── tests/             pytest suite
├── docs/              architecture overview, ADRs, roadmap, assets
└── pyproject.toml
```

</details>

## 🗺 Roadmap

| # | Milestone | State |
|:-:|---|:---:|
| 0 | Project foundation | ✅ |
| 1 | Platform: window, input, events, time, game loop | ✅ |
| 2 | Graphics: renderer, colour, transform, camera, primitives | ✅ |
| 3 | ECS and scene serialization | ⏭ next |
| 4 | Resources, physics, animation, audio | ⬜ |
| 5 | Python scripting | ⬜ |
| 6 | Editor | ⬜ |
| 7 | Production readiness: profiling, packaging, example game | ⬜ |

Details, known limitations and the engineering TODO live in
[docs/development/roadmap.md](docs/development/roadmap.md).

## 🧪 Quality

```powershell
.\.venv\Scripts\python -m pytest                       # 345 tests at Milestone 2
.\.venv\Scripts\python -m pytest --cov=engine          # ~99% coverage at Milestone 2
.\.venv\Scripts\python -m ruff check .
.\.venv\Scripts\python -m ruff format --check .
```

Integration tests use SDL's dummy video driver, so they need no display.

## 📚 Documentation

| Document | What it covers |
|---|---|
| [Architecture overview](docs/architecture/overview.md) | Layers, boundaries, frame flow |
| [Roadmap and TODO](docs/development/roadmap.md) | Milestones, open work |
| [ADR 0001](docs/adr/0001-python-pygame-ce-pymunk.md) | Why Python, pygame-ce, pymunk, imgui-bundle |
| [ADR 0003](docs/adr/0003-event-bus.md) | Event bus semantics |
| [ADR 0004](docs/adr/0004-fixed-timestep-and-spiral-of-death.md) | Fixed timestep and the spiral of death |
| [ADR 0005](docs/adr/0005-platform-abstraction-and-application-lifecycle.md) | Platform abstraction and application lifecycle |
| [ADR 0006](docs/adr/0006-graphics-architecture.md) | Graphics architecture and conventions |
| [CHANGELOG](CHANGELOG.md) | What changed, per milestone |

---

<div align="center">
<sub>NEXUS is an engineering and learning project: built carefully, one verified milestone at a time.</sub>
</div>

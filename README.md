# NEXUS Engine

A general-purpose 2D game engine for Windows, written in Python 3.12+ with its own
core, ECS, scene system, resource management, physics integration, scripting API and
(eventually) editor. Rendering/windowing (pygame-ce) and physics (pymunk) sit behind
internal interfaces so native backends can replace them later.

**Status:** Milestone 0 (project foundation). No engine functionality exists yet - see
[docs/development/roadmap.md](docs/development/roadmap.md).

## Setup (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev,editor]"
.\.venv\Scripts\python -m pytest
```

## Layout

| Path | Purpose |
|---|---|
| `engine/` | Runtime library (no editor dependencies) |
| `editor/` | Editor application, built on `engine/` |
| `examples/` | Small demo games |
| `tests/` | pytest suite |
| `docs/` | Architecture, ADRs, roadmap, API docs |

See [docs/architecture/overview.md](docs/architecture/overview.md) and the
[ADRs](docs/adr/).

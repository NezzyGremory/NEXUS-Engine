# NEXUS Engine

A general-purpose 2D game engine for Windows, written in Python 3.12+ with its own
core, ECS, scene system, resource management, physics integration, scripting API and
(eventually) editor. Rendering/windowing (pygame-ce) and physics (pymunk) sit behind
internal interfaces so native backends can replace them later.

**Status:** Milestone 1 complete (platform foundation: events, time, window/input, application
loop). No rendering, ECS or physics yet - see
[docs/development/roadmap.md](docs/development/roadmap.md).

## Setup (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev,editor]"
.\.venv\Scripts\python -m pytest
```

## Run the demo

```powershell
.\.venv\Scripts\python examples/window_demo/main.py            # real window, Esc quits
.\.venv\Scripts\python examples/window_demo/main.py --headless --frames 120
```

## Quality checks

```powershell
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m ruff check .
.\.venv\Scripts\python -m ruff format --check .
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

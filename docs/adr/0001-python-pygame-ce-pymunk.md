# ADR 0001: Python 3.12, pygame-ce, pymunk, imgui-bundle

**Status:** Accepted (Milestone 0)

## Context
Verified on the dev machine: Python 3.12.10 (3.13 also installed), pip 25, Git 2.55.
Installed in a project `.venv`: pygame-ce 2.5.8, pymunk 7.4.0, imgui-bundle 1.93.101,
pytest 9.2, pyinstaller 6.22.

## Decision
- **pygame-ce** over raw SDL3 bindings for windowing/input/initial rendering: mature,
  prebuilt Windows wheels, SDL2-based today. SDL3 Python bindings are less settled.
  Hidden behind `engine.platform` / `engine.graphics` interfaces so the choice is reversible.
- **pymunk** behind `engine.physics` interface; components never expose pymunk types.
- **imgui-bundle** (not the older `pyimgui`) for the editor: actively maintained, has
  prebuilt wheels, includes backends. Optional dependency (`[editor]`), so the
  runtime does not require it.
- Python 3.12 pinned as the baseline (`requires-python >= 3.12`).

## Consequences
Pure-Python rendering throughput is limited; sprite batching and profiling are
deferred to Milestone 2/7. imgui-bundle's pygame/SDL integration will need
verification in Milestone 6.

# Roadmap

| # | Milestone | Status |
|---|---|---|
| 0 | Project foundation | Complete |
| 1 | Platform foundation: window, input, events, game loop, time | Not started |
| 2 | Graphics: renderer abstraction, textures, sprites, camera, ordering | Not started |
| 3 | ECS and scene (registry, systems, JSON serialization) | Not started |
| 4 | Engine systems: resources, physics, animation, audio | Not started |
| 5 | Scripting | Not started |
| 6 | Editor | Not started |
| 7 | Production readiness: profiling, packaging, example game | Not started |

A milestone is complete only when: implementation exists, tests pass, no critical
errors remain, docs are updated, and a small example demonstrates it.

## Engineering TODO

- [ ] M1: decide fixed-timestep accumulator policy (max catch-up steps) - ADR
- [ ] Decide pygame-ce vs SDL3 bindings for windowing (ADR 0003 pending; current default pygame-ce)
- [ ] Set up CI (optional, once a remote exists)
- [x] Ruff configured (mypy still open)

# Roadmap

| # | Milestone | Status |
|---|---|---|
| 0 | Project foundation | Complete |
| 1 | Platform foundation: window, input, events, game loop, time | Complete - awaiting approval |
| 2 | Graphics: renderer abstraction, textures, sprites, camera, ordering | Not started |
| 3 | ECS and scene (registry, systems, JSON serialization) | Not started |
| 4 | Engine systems: resources, physics, animation, audio | Not started |
| 5 | Scripting | Not started |
| 6 | Editor | Not started |
| 7 | Production readiness: profiling, packaging, example game | Not started |

A milestone is complete only when: implementation exists, tests pass, no critical
errors remain, docs are updated, and a small example demonstrates it.

## Engineering TODO

- [x] M1: fixed-timestep catch-up policy (ADR 0004)
- [x] Ruff configured
- [ ] Configure mypy (type hints are present but not machine-checked)
- [ ] Decide pygame-ce vs SDL3 bindings long-term (ADR 0001 default: pygame-ce)
- [ ] M2: window-to-renderer integration (surface/texture ownership) and VSync option
- [ ] Higher-precision frame limiter (Windows `time.sleep` granularity ~1-15 ms)
- [ ] Text input events (`TEXTINPUT`) - needed by the editor (M6)
- [ ] Gamepad input
- [ ] Per-frame Input snapshot if game code ever runs off the main thread
- [ ] Set up CI (once a remote exists)

# ADR 0004: Fixed timestep with clamped delta and capped catch-up

**Status:** Accepted (Milestone 1)

## Problem
A fixed-timestep loop that must run `frame_time / fixed_dt` updates per frame enters
a *spiral of death* when updates cost more than `fixed_dt`: each frame owes more work,
takes longer, and owes still more. A single stall (window drag, breakpoint) does the same.

## Decision (`engine.core.time.FrameClock`)
1. `max_frame_delta` (default 0.25 s) clamps measured frame time.
2. `max_catchup_steps` (default 5) caps the accumulator at `steps * fixed_dt`; excess is
   discarded and exposed as `dropped_time`.
3. Interpolation `alpha = accumulator / fixed_dt` (always in `[0, 1]`).
4. A 1e-9 epsilon prevents float drift from losing a step at the cap.

Defaults: 1/60 s step, so a long stall costs at most 5 updates in the next frame.

## Trade-offs
Under sustained overload the simulation runs in slow motion rather than freezing.
Determinism relative to wall-clock is lost while overloaded; determinism of each
step is preserved. Alternatives rejected: unbounded catch-up (spiral), adaptive
`fixed_dt` (breaks physics determinism).

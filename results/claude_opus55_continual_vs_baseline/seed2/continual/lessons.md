# Lessons: Box-Structure Assembly (UR5e sim)

## Workflow
1. `list_memory` → `get_task` → `observe`. Record each part's size and current pose. Note any parked part that sits on another parked part.
2. Derive every target before the first move. Save one table to `memory/plan_current.json` with each part's size, target, and a one-line justification per axis.
3. Run the pre-move check (below) in `run_python`. Fix targets until it is clean.
4. Move all parts bottom-up.
5. Verify (below), update `notes.md`, and `submit`.
6. One wrong part fails the whole task.

## Memory hygiene
- Any plan file found in memory belongs to an old structure. At task start, overwrite or blank every plan file (`.json` and `.md`). Never reuse their targets.
- Keep reusable notes only in `notes.md`.
- Take every `move_part` argument from the saved table. To revise a target, edit the file first, then re-print it.

## Snapping positions
- Get the image scale from known part sizes. Sizes are multiples of 0.01 m, and centers sit on a 5 mm grid.
- Use exactly one justification per axis:
  - **z:** z = support top + h/2, chained up the stack.
  - **Flush with a neighbor:** center = neighbor_center ± (neighbor_half + own_half).
  - **Flush with an outer edge:** center = edge ∓ own_half.
  - **Measured:** pixel distance ÷ scale. Use only when no contact relation exists.
- Symmetric frames snap cleanly: posts sit under bar ends and bars are centered on posts. Check that bar_half = post_span/2 + post_half.
- Small parts resting on a bar with no sideways contact are the #1 failure source:
  - Measure their edges in two views, and check that the views agree.
  - List candidate positions 5 mm apart and pick the one that matches the edges.
- For each small filler (0.01–0.03 m), write its adjacency chain and confirm it is gap-free in both the top and side views.

## Pre-move check (run_python on the table)
- **Overlaps:** for every pair of parts, flag it if all three axes have |Δ| < half-sum − 1 mm. Any hit means a target is wrong.
- **Support:** every part except those on the base plate needs at least one part whose top equals its bottom (±1 mm) and whose footprint overlaps it. Sort this support graph topologically to get the build order.

## Build order
- Follow the support graph bottom-up. This has given ≤1 planner rejection on builds of 7–31 parts.
- Place a small low filler in a pocket before its taller neighbors. Otherwise, place long bars before the fillers that abut them.
- If a parked part sits on another parked part, move the top one first.

## move_part behavior
- Make one `move_part` call per turn and wait for its result. Extra calls in the same turn are rejected; they cause no harm but waste calls.
- A move takes ~30–135 s.
- `ok: true` means the part reached the commanded pose, not that the target was correct.
- Typical residuals:

| Situation | Residual |
|---|---|
| Free, stacked, or on the base plate | <0.15 mm and <0.01° yaw |
| Squeezed between neighbors | 0.5–1.1 mm (passes) |
| Several mm | Collision or wrong target |

- `planning_cpu_budget` with `sim_steps: 0` means the part did not move. Work through these in order:
  1. If something is parked on top of the part, move that first, then retry.
  2. Otherwise, place a different part, then retry once.
  3. If it fails twice, move the tall neighbors away, place the part, then re-place the neighbors.

## Final verification
**Required** if any axis was "Measured", there are more than 10 parts, or any move had a residual >0.5 mm or a retry. In that case, run one script:
1. Compare the achieved poses from `observe` with the targets, and flag any difference >1.5 mm.
2. Re-run the overlap and support checks on the achieved poses.
3. Re-derive each bar-resting small part from two views, independently of the plan.
4. Confirm that any temporarily moved parts are back.

**Optional** for small, fully symmetric frames where every axis is snapped by contact and every move residual is <0.2 mm. Each `move_part` result already confirms its pose. Skipping has passed three times (7, 7, and 31 parts).

Tolerance: ≤1.5 mm passes; 5 mm fails.

## Budget
| Parts | Tool calls | Tokens | Notes |
|---|---|---|---|
| 7 | 15 | ~96–105k | |
| 24 | ~33 | | |
| 29 | 38 | ~600k | |
| 30 | ~60 | | Includes recovery |
| 31 | 41 | ~705k | |

- Expect about n + 8 calls without retries.
- Budget has never been the constraint. Spend calls on derivation and verification, not retries.
# Block-stacking lessons (UR5e sim, move_part)

## Tool rules
- Only ONE `move_part` may run per turn. A second call in the same turn is rejected and wastes a call.
  - This has happened in many builds, including the last one.
  - Before sending, check that the turn contains exactly one `move_part`.
- `observe`, `get_task`, `run_python` and the memory tools can run in parallel. `run_python` needs a `"code"` argument.
- Move cost:
  - A successful move takes about 35–140 s and 850–1700 sim steps.
  - A rejected plan takes about 28 s and 0 steps.
- Budget is not tight:
  - Clean builds use about one move per part plus 4–6 overhead calls.
  - Builds with rejections use 1.3–1.7 calls per part. 19 parts took 29–32 calls.
  - Spend spare calls on re-checking targets, not on extra observes.

## Workflow
1. In turn 1, run `list_memory`, `read_memory`, `get_task` and `observe` in parallel. Memory was read at the end in a past build, which defeats its purpose.
2. Record every part's `size_m` [x, y, z]. Identical sizes usually play paired or mirrored roles (posts, rails, caps).
3. Read positions as follows:
   - x from the front view.
   - y from the side or top view.
   - z only from stacking order, never from pixels.
4. Write a target table listing center, support and flush edges for each part.
   - A table in your reasoning is enough when every target is derived exactly.
   - Above about 20 parts, or with any uncertainty, write `targets.json` with `run_python`.
5. Resolve every ambiguous target before the first move. If you change a target, update the table first, then move.
6. Move parts bottom-up. After each move, check `ok`, `reason`, and that the error is under about 0.5 mm.
7. Run a final `observe`, compare it against the table, update memory, then submit.

## Snapping positions
- Positions are part centers. `size_m[2]` is height.
- Keep a running top-z per footprint:
  - Ground part: z = h/2.
  - Stacked part: z = top_below + h/2, and the new top = top_below + h.
  - Columns on one plate can have different heights.
- Plank on two supports: support center = plank center ± (plank half-length − support half-width).
- Parts on plank ends usually share x and y with the posts below.
- Derive centers from edges: center = flush edge ± half-size.
- Grid phase:
  - 10/30/50 mm dimensions give centers on odd 5 mm steps.
  - 20/40/60 mm dimensions give centers on 10 mm steps.
  - An off-phase center means an edge was misread.
- Targets lie on a 5 mm grid. Symmetric structures mirror about a round center line.
- If two parts in one stack differ by exactly 5 mm, re-check both.
- Use yaw 0 unless the images clearly show the long axis swapped.

## High-risk parts
- Most failures are wrong targets (5–20 mm off), not bad placement.
- The riskiest parts are unique-size, small or off-center: tabs, pins, offset blocks, short stacked layers.
- Check each one twice, independently:
  - Measure its x and y extents relative to a known neighbour's edge.
  - Compute the center and check the grid phase.
- Check support: each part's bottom z must equal the top of something directly under its footprint.

## Planner rejections
`reason: "planning_cpu_budget"` means no plan was found and the part did not move.
1. Place a different part, usually the mirrored twin or the next part in the same level, then retry the rejected one.
   - This has worked every time, including 6 of 6 in one build.
   - It worked even when two different parts were rejected back-to-back.
   - Rejections often hit the first part of a pair; its twin then succeeds.
2. If the same command fails twice with other moves in between, suspect the target: an overlap with a neighbour or a wrong z. Correcting a neighbour by one grid step has fixed repeated failures.
3. Never retry an identical command back-to-back.

## Verification
- Tolerance:
  - Errors up to about 1.6 mm and 0.07° have passed.
  - 5 mm failed.
  - Typical error is 0.02–0.6 mm.
- Large base plates moved from far away may land 1–1.6 mm off. That is acceptable.
- Later moves can nudge placed parts, especially under wide parts and next to flush neighbours.
- After the final `observe`, re-place any part that is:
  - more than 2 mm off its target,
  - rotated more than 0.2°, or
  - not upright.
- If a direct re-place fails, move the part to a free floor spot first, then retry.
- The observe check catches disturbance, not misread targets. Re-derive the high-risk targets from the images before submitting.

## Build order
- Build strictly bottom-up: base plate, posts, rails or plates, then caps and top blocks.
- Within a level, place parts that would block gripper approach last.
- After placing an overhanging or off-center part, re-observe its supporter.

## Memory
- Before submitting, save brief general notes: rules, snapping formulas, rejection handling and pitfalls.
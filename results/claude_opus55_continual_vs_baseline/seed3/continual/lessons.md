# Lessons

## Workflow that works
1. In the first message, call `read_memory("notes.md")` and `get_task` together. Batching these non-move calls is fine. Skip `list_memory`.
   - `get_task` gives the part list, exact `size_m`, and the target images.
2. Call `observe` only if `get_task` lacks exact sizes or indices. Every `move_part` result echoes `size_m`.
3. Plan every target pose before moving anything. Write a bottom-up table with part, x, y, z, and the parts it rests on.
4. **Issue exactly ONE `move_part` per message, then wait for its result.** Extra moves in a batch are rejected and still count.
5. Check each result for `ok`, `upright`, `error.position_m` ≲ 1.5 mm, and `orientation_error_deg` < 0.1°.
6. Call `write_memory`, then `submit`.

## Reading the images
- The front view shows x horizontally and z vertically. The side view shows y horizontally and z vertically.
- Match each rectangle to a part by its extents against `size_m`. Same-size parts are interchangeable.
- **Snap edges, not centers.** Center = edge ± size/2.
  - Vertical: z_center = top of supports + own_height/2.
  - A spanning part's edges usually coincide with its supports' outer edges.
- **Cross-check before moving.** List every part's x, y, and z ranges and confirm they match both views. Use `run_python` if available.
- Parts sharing a z-range must not interpenetrate. Neighbors usually touch: one part's c + s/2 equals the next part's c − s/2.
- Small, thin, or odd-sized upper parts are the usual source of plan errors.
  - Recompute all 4 of their x/y edges against every neighbor and the outline.
  - Don't default their centers onto grid lines shared with larger parts.

## Support contact
- The grader checks support relations. `missing_support_A_B` means A doesn't really rest on B.
- Every support's top z must equal the part's bottom z, with real x/y overlap.
- Place all of a bridge's supports first, at equal top z. Then place the bridge.
- Re-issue a move only if either holds:
  - the orientation error is ≳ 0.1°, or
  - a later part rests on it and the error is ≳ 0.05°.

## Planner and tool behavior
- A move takes ~50–170 s. Commanding the exact nominal stacked z works directly.
- `ok: false, reason: "planning_cpu_budget"` with `sim_steps: 0` is transient. The part didn't move.
  - Place another independent part, then retry. This has always worked eventually.
  - One part needed 3 failures before succeeding. Keep interleaving other ready parts between its retries rather than retrying it back-to-back.
  - Keep a queue of independent parts that are ready to place, so a rejection never stalls you.
  - Don't `observe` after this rejection.
- The `move_part` error measures only the distance to the commanded pose. It can't detect a wrong plan.
- Settled z sinks slightly as the stack grows. This is normal, so keep commanding nominal z.
  - ~5 µm near the floor.
  - ~0.05–0.1 mm at 10–12 cm.
  - ~0.2 mm at 15–23 cm.
- Results have graded correct with errors up to ~1.5 mm, including a large base plate at 1.49 mm and 0.056°. Don't redo parts under ~1.5 mm with orientation < 0.1°.

## Verification before submit
- If every move result was clean, skip the final `observe`. This has passed in 6 tasks, up to 31 parts.
- If a multi-support part has orientation ≥ 0.1° or error > 1.5 mm, `observe` once. Check each support pair's z within ~0.3 mm and the footprint overlap.
- Re-compare the planned coordinates against the images once before submitting.

## Budget
- Expect 1 call per part plus ~3 calls of overhead, plus CPU-budget retries.
  - Retry rates vary widely, from 0 to ~30% of moves. One 19-part task had 8 rejections.
  - Reserve ~30% extra.
- Results so far:
  - 7 parts: 11–12 calls.
  - 19 parts: 29 and 31 calls.
  - 29 parts: 37 calls.
  - 31 parts: 41 calls.
- Spend thinking up front on exact coordinates, support pairs, and overlaps rather than on observes or re-moves.
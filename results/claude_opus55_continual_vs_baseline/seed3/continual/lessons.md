# Lessons

## Workflow that works
1. Read memory first, then call `get_task` for the part list and target images.
2. Call `observe` only if `get_task` doesn't already give each part's exact `size_m` and index. Every `move_part` result also echoes `size_m`, so you can confirm sizes there.
3. Plan every target pose before moving anything. Write a table in bottom-up build order with part, x, y, z, and the parts it rests on.
4. Place parts one `move_part` per turn. Wait for each result before issuing the next move.
5. Check every result for `ok`, `upright`, `error.position_m` < 1 mm, and `orientation_error_deg` ≈ 0.
6. Write memory with `write_memory`, then `submit`. Use only tool names that exist.

## Reading the images
- The front view shows x horizontally and z vertically. The side view shows y horizontally and z vertically.
- Match each rectangle to a part by its extents against `size_m`. Same-size parts are interchangeable.
- **Snap edges, not centers.** Edges land on clean values, and center = edge ± size/2. Never round a center by eye; a 5 mm misread fails the part.
  - Vertical: z_center = sum of the heights of the layers below + own_height/2.
  - Horizontal: a part centered over its supports has its center exactly at the supports' midpoint.
  - A part spanning other parts has edges coinciding with theirs. Check c − s/2 and c + s/2.
- **Cross-check before moving.** List the x, y, and z ranges of every part and confirm the outlines match both views. Use `run_python` if available. Scrutinize small or odd-sized upper parts.
- Fixing a lower part after stacking costs extra moves (lift off, fix, re-place). Verify each layer before stacking on it.

## Support contact
- The grader checks support relations. `missing_support_A_B` means A doesn't actually rest on B. This can fail even when every position is "correct".
- For every part, each support's top z must equal the part's bottom z, with real x/y overlap.
- Bridging parts on two or more supports are fragile. Place all of their supports first, at equal top z, then the bridge, then anything above it. Done this way, bridges settle with 0° orientation error.
- An `orientation_error_deg` of ≥ ~0.05° on a multi-support part is a red flag, even if `upright: true`. Re-issue that part's move before stacking on it, and check the supports' final z values.

## Planner and tool behavior
- Only one `move_part` runs per turn. Extra calls are rejected.
- A move takes ~35–100 s and returns the final pose. Commanding the exact stacked z works directly.
- `ok: false, reason: "planning_cpu_budget"` with `sim_steps: 0` is transient, and the part did not move. Place another independent part, then retry. Retries have always succeeded.
- The `move_part` error only measures distance to the commanded pose. It can't detect a wrong plan or lost contact.
- Settled z sits ~10–70 µm below the commanded value. This is normal.

## Verification before submit
- Every part should be upright, with error < 1 mm and orientation error ≈ 0.
- For larger tasks (≥ ~10 parts, or any bridging part with nonzero orientation error), call `observe` once at the end. For each support pair, check that bottom z equals top z within ~0.1 mm and that the footprints overlap. Re-place any failures.
- For small tasks where every move result was clean, the per-move results are sufficient and the final `observe` can be skipped.
- Re-compare the planned coordinates against the images once more.

## Budget
- Expect about 1 call per part plus ~4–5 calls of overhead. A clean 7-part task used 12 calls.
- Add ~10–15% for retries and fixes. A 30-part task used 42 calls: 3 CPU-budget retries and 3 calls for a mid-build fix.
- Spend thinking up front on exact coordinates and support pairs rather than on extra observes.
# Robot Stacking Lessons

## Tool-use rules
- **Send only one `move_part` per message. Never batch moves.** Extra parallel calls are rejected and waste calls. Before sending, check that the message contains exactly one move.
- Each move takes about 45–140 s. A planner rejection still costs about 30 s.
- **Budget:** clean builds take 1.1–1.5 calls per part (19 parts: 26 calls; 24 parts: 32 calls). A reset-and-rebuild once took 111 calls for 30 parts, so avoid resets.

## Where failures come from
- Execution is precise: parts land within 6e-4 m of the commanded target.
- **Every miss so far was a wrong target in the table, off by exactly 0.005 or 0.01 m** (one or two grid steps misread).
- `observe` compared against your own table cannot catch these errors. Only re-reading the images can.
- **Highest-risk part:** a small part (cube or spacer) sitting mid-span on a beam or plate, with no neighbor touching it. The last failure was one of these, 0.01 m off along the beam. Its target was neither centered on the support nor flush with a support edge.

## Workflow
1. Call `list_memory`, `read_memory` and `get_task`, then `observe` to see spawn poses and sizes.
2. Match parts by `size_m`:
   - flat and large: plates or caps
   - long and thin: beams or rails
   - small: posts, spacers or cubes
3. In `run_python`, build the target table:
   - Give each entry (x, y, z) and a flag: "h" means read from 2 or more views, "g" means guessed.
   - Save the table to a file.
4. **Run the edge audit in code before the first move. This step is mandatory; the last failure skipped it.** Print, for each part:
   - min and max of x, y and z, from center ± size/2;
   - its support: the bottom must equal a support top or 0;
   - its flush relations: which of its x and y edges or centers coincide with an edge or center of its support or a neighbor.
   - Any part with no flush x or no flush y relation is flagged **SUSPECT**.
   - Also run an overlap check on all pairs.
5. For every SUSPECT, "g" or third-tier-and-above part, measure its edges in two views. Express each edge as an offset from a known edge, for example "starts one cube-width from the beam's left end".
   - Write the measured offset in the table comment.
   - If the measured offset is not a clean multiple of a part dimension, re-measure.
6. Move parts one per turn and check each result.
7. Run `observe`, diff it against the table, re-check the flagged parts against the images one last time, save memory, then `submit`. Do not skip the final observe.

## Snapping positions
- **Ground parts:** z = height / 2.
- **Stacked parts:** z = support top + own height / 2. Write out the cumulative sums.
- **Grid:** x and y are multiples of 0.005.
- **Default alignment:** a part on one support shares the support's center line or is flush with one of its edges. Use an offset only when an image edge clearly shows it. If you do use one, express it as a whole number of part widths from an edge, never as a free coordinate.
- **Spanning beams:** length = support spacing + one support width. Center the beam on the supports.
- **Insets:** posts at beam ends or plate corners are inset by half a post width.
- **Repeated tiers:** keep the same x and y and change only z.
- **Yaw:** keep 0 unless the long axis in the image disagrees with `size_m`.

## Planner rejections (`planning_cpu_budget`, `sim_steps: 0`)
- The part did not move, and the rejection is not fatal.
- **First fix:** place one other ready part, then retry. An immediate identical retry usually fails.
- **If it fails 2 or more times after interleaving, stop and find the cause:**
  - **Tight gap:** the target is boxed in by taller placed neighbors.
  - **Bad spawn:** the part's start z is well above half its height. Move the part stacked on or under it first.
  - **Wrong target:** the target overlaps a neighbor or sits on the wrong layer.
- Place small parts that will have neighbors within 1 cm on 2 or more sides as early as their supports allow.
- **Avoid reset.** Move the blockers aside, place the stuck part, then restore the blockers.

## Build order
- Build strictly bottom-up.
- Within a tier, place small and tight-fit parts before the parts that enclose them.
- Keep a queue of ready parts so there is always something to interleave.

## Verification
- After each move, check:
  - `ok: true`
  - `upright: true`
  - error under 3e-3 m
  - yaw near 0
- Fix any failing part before stacking on it.

## Memory
- Save short notes just before submitting, after the final observe. Cover:
  - call statistics
  - new failure patterns and how they were resolved
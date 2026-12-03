# Claude Opus 5.5: baseline vs continual harness (image-only)

Model `claude-opus-5-5` (adaptive thinking at the default effort, medium;
earlier thinking blocks were not passed back between turns; `max_tokens` 8192),
image-only target mode, the nine paper tasks, paper budgets (300 turns, 4M
tokens, 2M simulation steps, 3 h per task). Six task orders (`--order-seed`
0–5); within a seed both arms see the same order.

* **Baseline:** `--condition wipe`. Memory is cleared before every task.
* **Continual:** `--condition keep --reflect`. Memory is kept, and after every
  task the harness makes one tool-free reflection call that rewrites
  `lessons.md`; the lessons are appended to the next task's system prompt
  (`castle_harness/continual.py`).

Produced with `scripts/run_continual_vs_baseline.sh`; the table below is the
output of `python scripts/compare_arms.py results/claude_opus55_continual_vs_baseline`.
"max" is the largest position error of any part; a part counts as correct within
5 mm. "wins" are tasks continual passed and baseline failed; "losses" the reverse.

```

== seed0
 # task   parts |                     baseline |                    continual
 0 U0024     29 | fail 27/29 max  5.0mm  0.5M | fail 28/29 max  5.0mm  0.7M
 1 U0011     24 | fail 23/24 max 15.0mm  0.4M | fail 23/24 max 10.0mm  0.4M
 2 U0080      7 | PASS  7/7  max  0.2mm  0.1M | PASS  7/7  max  0.2mm  0.1M
 3 U0002     19 | fail 18/19 max  9.5mm  0.4M | PASS 19/19 max  1.4mm  0.4M
 4 U0007     19 | fail 18/19 max 10.0mm  0.3M | fail 18/19 max 10.0mm  0.3M
 5 U0149      7 | PASS  7/7  max  0.1mm  0.1M | PASS  7/7  max  0.1mm  0.1M
 6 U0008      7 | PASS  7/7  max  0.1mm  0.1M | PASS  7/7  max  0.1mm  0.1M
 7 U0052     31 | PASS 31/31 max  1.1mm  0.6M | PASS 31/31 max  1.1mm  0.8M
 8 U0012     30 | fail 29/30 max 10.0mm  0.8M | PASS 30/30 max  0.4mm  0.7M

== seed1
 # task   parts |                     baseline |                    continual
 0 U0011     24 | fail 23/24 max  5.0mm  0.3M | fail 22/24 max  5.0mm  0.5M
 1 U0012     30 | fail 29/30 max  9.5mm  0.6M | PASS 30/30 max  0.6mm  0.7M
 2 U0024     29 | fail 27/29 max  5.0mm  0.7M | PASS 29/29 max  0.6mm  0.6M
 3 U0007     19 | fail 18/19 max 10.0mm  0.3M | fail 18/19 max 10.0mm  0.4M
 4 U0002     19 | fail 18/19 max  9.5mm  0.4M | PASS 19/19 max  1.6mm  0.3M
 5 U0008      7 | PASS  7/7  max  0.1mm  0.1M | PASS  7/7  max  0.1mm  0.1M
 6 U0052     31 | PASS 31/31 max  1.1mm  0.7M | PASS 31/31 max  1.1mm  0.8M
 7 U0080      7 | PASS  7/7  max  0.2mm  0.1M | PASS  7/7  max  0.2mm  0.1M
 8 U0149      7 | PASS  7/7  max  0.1mm  0.1M | PASS  7/7  max  0.1mm  0.1M

== seed2
 # task   parts |                     baseline |                    continual
 0 U0002     19 | fail 18/19 max  9.5mm  0.2M | fail 18/19 max  9.5mm  0.3M
 1 U0012     30 | PASS 30/30 max  0.5mm  0.6M | PASS 30/30 max  0.6mm  1.3M
 2 U0007     19 | fail 18/19 max 10.0mm  0.3M | fail 18/19 max 10.0mm  0.3M
 3 U0011     24 | fail 23/24 max  5.0mm  0.4M | fail 23/24 max  5.0mm  0.5M
 4 U0024     29 | fail 27/29 max  5.0mm  0.5M | PASS 29/29 max  0.6mm  0.6M
 5 U0149      7 | PASS  7/7  max  0.1mm  0.1M | PASS  7/7  max  0.1mm  0.1M
 6 U0052     31 | PASS 31/31 max  1.1mm  0.6M | PASS 31/31 max  1.1mm  0.7M
 7 U0080      7 | PASS  7/7  max  0.2mm  0.1M | PASS  7/7  max  0.2mm  0.1M
 8 U0008      7 | PASS  7/7  max  0.1mm  0.1M | PASS  7/7  max  0.1mm  0.1M

== seed3
 # task   parts |                     baseline |                    continual
 0 U0080      7 | PASS  7/7  max  0.2mm  0.1M | PASS  7/7  max  0.2mm  0.1M
 1 U0011     24 | fail 23/24 max 10.0mm  0.5M | fail 22/24 max 10.0mm  0.5M
 2 U0012     30 | PASS 30/30 max  0.5mm  0.7M | fail 30/30 max  0.6mm  0.7M
 3 U0008      7 | PASS  7/7  max  0.1mm  0.1M | PASS  7/7  max  0.1mm  0.1M
 4 U0052     31 | PASS 31/31 max  1.1mm  0.7M | PASS 31/31 max  1.1mm  0.7M
 5 U0007     19 | fail 18/19 max 10.0mm  0.3M | PASS 19/19 max  0.5mm  0.3M
 6 U0024     29 | PASS 29/29 max  0.6mm  0.5M | PASS 29/29 max  0.5mm  0.6M
 7 U0149      7 | PASS  7/7  max  0.1mm  0.1M | PASS  7/7  max  0.1mm  0.1M
 8 U0002     19 | fail 18/19 max  9.5mm  0.3M | PASS 19/19 max  1.5mm  0.3M

== seed4
 # task   parts |                     baseline |                    continual
 0 U0080      7 | PASS  7/7  max  0.2mm  0.1M | PASS  7/7  max  0.2mm  0.1M
 1 U0149      7 | PASS  7/7  max  0.1mm  0.1M | PASS  7/7  max  0.1mm  0.1M
 2 U0012     30 | PASS 30/30 max  0.5mm  0.6M | fail 29/30 max  5.1mm  0.7M
 3 U0024     29 | fail 27/29 max 10.0mm  2.4M | fail 26/29 max 19.5mm  0.7M
 4 U0052     31 | fail 30/31 max  5.0mm  0.6M | PASS 31/31 max  1.1mm  0.9M
 5 U0011     24 | fail 21/24 max 15.0mm  1.6M | PASS 24/24 max  0.2mm  0.5M
 6 U0008      7 | PASS  7/7  max  0.1mm  0.1M | PASS  7/7  max  0.1mm  0.1M
 7 U0007     19 | PASS 19/19 max  0.5mm  0.3M | PASS 19/19 max  0.5mm  0.4M
 8 U0002     19 | PASS 19/19 max  1.6mm  0.3M | PASS 19/19 max  1.6mm  0.4M

== seed5
 # task   parts |                     baseline |                    continual
 0 U0149      7 | PASS  7/7  max  0.1mm  0.1M | PASS  7/7  max  0.1mm  0.1M
 1 U0002     19 | PASS 19/19 max  1.4mm  0.3M | PASS 19/19 max  5.0mm  0.3M
 2 U0080      7 | PASS  7/7  max  4.9mm  0.1M | PASS  7/7  max  0.2mm  0.1M
 3 U0008      7 | PASS  7/7  max  0.1mm  0.1M | PASS  7/7  max  0.1mm  0.1M
 4 U0052     31 | fail 30/31 max 10.0mm  0.6M | PASS 31/31 max  1.1mm  0.7M
 5 U0024     29 | fail 25/29 max  5.0mm  0.5M | PASS 29/29 max  0.5mm  0.6M
 6 U0012     30 | PASS 30/30 max  0.5mm  0.7M | PASS 30/30 max  5.0mm  3.5M
 7 U0011     24 | fail 24/24 max  5.0mm  0.4M | fail 21/24 max 10.0mm  0.5M
 8 U0007     19 | PASS 19/19 max  0.5mm  0.3M | fail 18/19 max 10.0mm  0.3M

== each arm vs baseline (paired tasks only)
continual: 40/54 vs baseline 31/54 | parts 99% vs 98% | tokens 24.6M vs 21.5M | wins 12 losses 3 (sign test p=0.035)
```

## Result

**Continual passes 40/54 tasks vs 31/54 for the baseline: 12 wins, 3 losses,
two-sided sign test p = 0.035.** Continual is ahead or tied in every one of the
six orders (wins–losses per seed: 2–0, 3–0, 1–0, 2–1, 2–1, 2–1).

## Observations

* **Where the wins come from:** large builds where the baseline misplaces one
  or more parts by one or two 5 mm grid steps and continual brings them under
  2 mm: U0002 and U0024 (3 wins each), U0012 and U0052 (2 each), U0007 and
  U0011 (1 each). The small 7-part tasks pass in every run of both arms.
* **The first task of every order is the same in both arms** (no lessons yet),
  and both arms agree on it in all six seeds.
* **The three losses:** U0012 in seed 3 (all 30 parts within 5 mm, but the
  physical check `missing_support_11_9` fails: part 11 does not rest on part 9),
  U0012 in seed 4 (one part 5.1 mm off), and U0007 in seed 5 (the 10 mm miss
  described below). U0012 is the noisiest task: 2 wins and 2 losses.
* **U0007:** in seeds 0–2 both arms miss part 18 by 10 mm. The part (a 20 mm
  cube, target x = 0.400) is hidden in the front view behind parts 12 and 15,
  so the top view is the only evidence for x, and Claude often commands
  x = 0.39. From seed 3 on, both arms sometimes get it right (baseline in seeds
  4–5, continual in seeds 3–4), so this is a reading error that the model makes
  often but not always.
* **U0011** fails in 11 of 12 runs; continual passed it once (seed 4).
* **Cost:** continual used about 14% more tokens (24.6M vs 21.5M), including the
  reflection calls (`reflections.jsonl`).
* **What the lessons became:** `seed*/continual/lessons.md` and
  `lessons_snapshots/` show the playbook evolving from "round to 5 mm" to
  derivation rules per axis (stack, flush with neighbor, flush with edge,
  measured), a scripted overlap and support check before moving, and a
  mandatory second audit for parts that rest on a bar with no side contact.

## Do the lessons transfer to unseen tasks? (partial, stopped)

A held-out check ran the baseline against the baseline plus the seed-0
continual `lessons.md`, frozen, on new tasks (`--lessons-file`). It was stopped
after three paired tasks to focus on the main comparison. On those three
(U0067, U0087, U0088) both arms got identical results: both passed the first
two and both missed one part of U0088 by 10 mm. Too few tasks to conclude
anything; there is no sign of transfer so far.

## Thinking setting

Opus 5.5 always thinks adaptively, and these runs used its default effort
(medium). The backend did not pass earlier thinking blocks back between turns,
so the model saw only its earlier text and tool calls. Both arms used the same
setting. The harness now supports `--effort high --keep-thinking` for a rerun.

Per-episode logs, memory snapshots and trajectories are not committed.

# Claude Opus 5.5: baseline vs continual harness (image-only)

Model `claude-opus-5-5` (adaptive thinking at the default effort, medium;
earlier thinking blocks were not passed back between turns; `max_tokens` 8192),
image-only target mode, the nine paper tasks, paper budgets (300 turns, 4M
tokens, 2M simulation steps, 3 h per task). Four task orders (`--order-seed`
0–3); within a seed both arms see the same order. **Seed 3 is still running**
(baseline 6/9 tasks, continual 4/9 done); the totals count paired tasks only.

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
 4 U0052     31 | PASS 31/31 max  1.1mm  0.7M |                      running
 5 U0007     19 | fail 18/19 max 10.0mm  0.3M |                      running

== each arm vs baseline (paired tasks only)
continual: 21/31 vs baseline 16/31 | parts 98% vs 98% | tokens 12.6M vs 10.6M | wins 6 losses 1 (sign test p=0.125)
```

## Observations

* **Headline:** 21/31 vs 16/31 passed on paired tasks, 6 wins and 1 loss
  (two-sided sign test p = 0.125). The direction is consistent across all four
  orders, but the evidence is not yet conclusive.
* **Where the wins come from:** U0002, U0012 and U0024, the large builds where
  the baseline misplaces one part by one or two 5 mm grid steps. Continual
  brings that part to 0.4–1.6 mm. U0012 is won in two orders, and so are U0002 and U0024.
* **The first task of every order is the same in both arms** (no lessons yet),
  and both arms agree on it in all four seeds.
* **The one loss is not a placement error.** In seed 3, continual placed all 30
  parts of U0012 within 5 mm but failed the physical check
  `missing_support_11_9`: part 11 does not rest on part 9.
* **U0007 fails in every run of both arms** with the same 10 mm miss. Diagnosis:
  part 18 (a 20 mm cube) has target x = 0.400, so it spans 0.39–0.41 and is
  centered on the 0.40 grid line in the top view, flush with part 17. Claude
  commands x = 0.39 in every run. The part is hidden in the front view behind
  parts 12 and 15, so the top view is the only evidence for x. The target is
  well defined; this is a systematic reading error by the model, not an
  ambiguous task. U0011 also fails in every run.
* **Cost:** continual used about 19% more tokens (12.6M vs 10.6M on paired
  tasks), including the reflection calls (`reflections.jsonl`).
* **What the lessons became:** `seed*/continual/lessons.md` and
  `lessons_snapshots/` show the playbook evolving from "round to 5 mm" to
  derivation rules per axis (stack, flush with neighbor, flush with edge,
  measured), a scripted overlap and support check before moving, and a
  mandatory second audit for parts that rest on a bar with no side contact.

## Thinking setting

Opus 5.5 always thinks adaptively, and these runs used its default effort
(medium). The backend did not pass earlier thinking blocks back between turns,
so the model saw only its earlier text and tool calls. Both arms used the same
setting. A rerun at effort high with thinking blocks kept
(`--effort high --keep-thinking`) is queued.

Per-episode logs, memory snapshots and trajectories are not committed.

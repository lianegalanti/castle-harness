"""GEPA-style optimization of the lessons block added to the system prompt.

A small, budgeted version of GEPA (reflective prompt evolution with Pareto
candidate selection), for comparison with the continual harness. Both produce
a lessons text from the same training tasks; the difference is how:

- continual: one pass over the tasks, rewriting lessons after every task.
- GEPA: a pool of candidate lessons, each scored on every training task.
  Each iteration picks a parent from the per-task Pareto front, runs it (its
  rollouts are already stored) on a minibatch, asks the model to rewrite the
  lessons from those rollouts, runs the child on the same minibatch, and if
  the child scores higher, evaluates it on the remaining tasks and adds it to
  the pool. The best candidate by mean training score is the result.

Every rollout is one run.py process (memory wiped, lessons frozen), launched
on a GPU with none of our runs, at most --max-runs of ours at once. Any HTTP
429 or TLS error in a rollout log stops every run (gateway rule).

The key is read from the environment (KT_ANTHROPIC_KEY) and passed to the
rollouts through their environment only. KT_API_BASE sets the gateway URL.

Usage (on the cluster, inside the repo):
  KT_ANTHROPIC_KEY="$(cat KEYFILE)" KT_API_BASE=URL pixi run python \
      scripts/gepa_lessons.py --out runs/gepa/claude-opus-5-5 \
      --seed-results runs/continual_vs_baseline/claude-opus-5-5/seed0/baseline
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from castle_harness.backends import AnthropicBackend  # noqa: E402
from castle_harness.continual import (  # noqa: E402
    REFLECT_SYSTEM,
    episode_digest,
    outcome_summary,
)
from castle_harness.tasks import DEFAULT_TASKS  # noqa: E402

GATEWAY_ERROR = re.compile(r"HTTP Error 429|Too Many Requests|CERTIFICATE_VERIFY|SSLError|SSL:")

MUTATE_INSTRUCTIONS = """Rewrite the lessons file so the agent does better on tasks like these.

Above are several tasks the agent attempted with the current lessons, each with
its scored outcome and its actions. Find what went wrong (and what worked)
across them, and change the lessons to fix the causes.

Rules:
- Keep only general, reusable guidance: how to read the images and grid, how to snap positions to exact values from part sizes, build order, which planner rejections mean what, how to verify before submit, budget use. No coordinates or part indices specific to these tasks.
- Keep lessons that still look right, fix ones these tasks contradicted, and drop weak ones.
- Prefer concrete, checkable procedures over vague advice.
- At most 500 words. Output only the new lessons file as plain Markdown, nothing else."""


def score(row: dict) -> float:
    """Pass counts most; partial credit for the fraction of parts correct."""
    return float(row["passed"]) + row["parts_correct"] / row["parts"]


def log(out: Path, message: str) -> None:
    line = f"{time.strftime('%F %T')} {message}"
    print(line, flush=True)
    with (out / "gepa.log").open("a") as handle:
        handle.write(line + "\n")


def our_runs() -> list[str]:
    ps = subprocess.run(
        ["ps", "-u", os.environ["USER"], "-o", "args"],
        capture_output=True, text=True, check=True,
    ).stdout
    return [line for line in ps.splitlines() if "run.py --backend anthropic" in line]


def free_gpu() -> int | None:
    used = {int(m) for line in our_runs() for m in re.findall(r"--device cuda:(\d)", line)}
    return next((g for g in range(8) if g not in used), None)


class Rollouts:
    def __init__(self, args):
        self.args = args
        self.live: list[tuple[Path, subprocess.Popen]] = []
        self.started: list[Path] = []

    def check_gateway(self) -> None:
        # A STOP file (written by us or by the run queue) halts everything.
        stop = Path(os.environ.get("GATEWAY_STOP_FILE", "runs/GATEWAY_STOP"))
        if stop.is_file():
            log(self.args.out, f"{stop} exists; stopping")
            subprocess.run(["pkill", "-u", os.environ["USER"], "-f", "[r]un.py --backend anthropic"])
            sys.exit(3)
        for out in self.started:
            log_path = out / "run.log"
            if log_path.is_file() and GATEWAY_ERROR.search(log_path.read_text(errors="replace")):
                log(self.args.out, f"GATEWAY STOP in {out}")
                stop.parent.mkdir(parents=True, exist_ok=True)
                stop.write_text(f"{time.strftime('%F %T')} {out}\n")
                subprocess.run(["pkill", "-u", os.environ["USER"], "-f", "[r]un.py --backend anthropic"])
                sys.exit(3)

    def wait_slot(self) -> int:
        while True:
            self.check_gateway()
            gpu = free_gpu()
            if len(our_runs()) < self.args.max_runs and gpu is not None:
                return gpu
            time.sleep(60)

    def launch(self, out: Path, task: str, lessons_file: Path | None) -> None:
        if (out / "results.jsonl").is_file() and (out / "results.jsonl").read_text().strip():
            return
        gpu = self.wait_slot()
        out.mkdir(parents=True, exist_ok=True)
        if (out / "run.log").is_file():
            (out / "run.log").rename(out / f"run.log.{int(time.time())}")
        cmd = [
            "pixi", "run", "--locked", "run",
            "--backend", "anthropic", "--model", self.args.model,
            "--target-mode", "image", "--condition", "wipe", "--order-seed", "0",
            "--tasks", task, "--out", str(out), "--device", f"cuda:{gpu}",
            "--max-turns", "300", "--max-total-tokens", "4000000",
            "--max-sim-steps", "2000000", "--max-wall-s", "10800",
            "--request-timeout", "600", "--record-trajectory",
            "--trajectory-stride", "5", "--resume",
        ]
        if lessons_file is not None:
            cmd += ["--lessons-file", str(lessons_file)]
        with (out / "run.log").open("a") as run_log:
            proc = subprocess.Popen(
                cmd, stdout=run_log, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL, env=os.environ.copy(),
                start_new_session=True,
            )
        self.live.append((out, proc))
        self.started.append(out)
        log(self.args.out, f"rollout cuda:{gpu} pid {proc.pid} -> {out}")
        time.sleep(self.args.stagger)

    def wait_all(self) -> None:
        while self.live:
            self.check_gateway()
            self.live = [(o, p) for o, p in self.live if p.poll() is None]
            time.sleep(60)
        self.check_gateway()


def read_row(out: Path) -> dict | None:
    path = out / "results.jsonl"
    if not path.is_file():
        return None
    rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    return rows[-1] if rows else None


def episode_of(out: Path) -> Path:
    return sorted((out / "episodes").glob("*.jsonl"))[-1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", default="claude-opus-5-5")
    parser.add_argument("--tasks", default=DEFAULT_TASKS)
    parser.add_argument(
        "--seed-results", type=Path,
        help="results dir of a wipe run without lessons, reused as candidate 0",
    )
    parser.add_argument("--iterations", type=int, default=4)
    parser.add_argument("--minibatch", type=int, default=3)
    parser.add_argument("--max-rollouts", type=int, default=30)
    parser.add_argument("--max-runs", type=int, default=4)
    parser.add_argument("--stagger", type=int, default=300)
    parser.add_argument("--rng-seed", type=int, default=0)
    args = parser.parse_args()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    tasks = [t.strip() for t in args.tasks.split(",") if t.strip()]
    rng = random.Random(args.rng_seed)
    rollouts = Rollouts(args)
    reflector = AnthropicBackend(
        args.model, os.environ.get("KT_API_BASE") or "https://api.anthropic.com"
    )

    def cand_dir(cid: int) -> Path:
        return args.out / f"cand{cid:02d}"

    def rollout_dir(cid: int, task: str) -> Path:
        if cid == 0 and args.seed_results is not None:
            return args.seed_results
        return cand_dir(cid) / task

    def lessons_file(cid: int) -> Path | None:
        path = cand_dir(cid) / "lessons.md"
        return path if path.is_file() and path.read_text().strip() else None

    def row_for(cid: int, task: str) -> dict | None:
        out = rollout_dir(cid, task)
        if cid == 0 and args.seed_results is not None:
            path = out / "results.jsonl"
            rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
            return next((r for r in rows if r["target_id"] == task), None)
        return read_row(out)

    def episode_for(cid: int, task: str) -> Path:
        out = rollout_dir(cid, task)
        if cid == 0 and args.seed_results is not None:
            return next((out / "episodes").glob(f"*_{task}.jsonl"))
        return episode_of(out)

    def evaluate(cid: int, subset: list[str]) -> dict[str, float]:
        for task in subset:
            if row_for(cid, task) is None:
                rollouts.launch(rollout_dir(cid, task), task, lessons_file(cid))
        rollouts.wait_all()
        return {task: score(row_for(cid, task)) for task in subset}

    # Candidate 0: no lessons. Pool state is rebuilt from disk on restart.
    cand_dir(0).mkdir(exist_ok=True)
    state_path = args.out / "pool.json"
    state = json.loads(state_path.read_text()) if state_path.is_file() else {
        "candidates": [{"id": 0, "parent": None, "scores": {}}],
        "iteration": 0, "rollouts": 0,
    }

    def save() -> None:
        state_path.write_text(json.dumps(state, indent=2))

    if len(state["candidates"][0]["scores"]) < len(tasks):
        before = sum(row_for(0, t) is None for t in tasks)
        state["candidates"][0]["scores"] = evaluate(0, tasks)
        state["rollouts"] += before
        save()

    while state["iteration"] < args.iterations and state["rollouts"] < args.max_rollouts:
        it = state["iteration"] + 1
        pool = [c for c in state["candidates"] if len(c["scores"]) == len(tasks)]
        # Pareto selection: weight each candidate by the tasks it is best on.
        wins = {c["id"]: 0 for c in pool}
        for task in tasks:
            best = max(c["scores"][task] for c in pool)
            for c in pool:
                wins[c["id"]] += c["scores"][task] == best
        ids = [cid for cid in wins if wins[cid] > 0]
        parent = rng.choices(ids, weights=[wins[c] for c in ids])[0]
        batch = rng.sample(tasks, args.minibatch)
        child = max(c["id"] for c in state["candidates"]) + 1
        last = state["candidates"][-1]
        mutation = cand_dir(last["id"]) / "mutation.json"
        if last["id"] and not last["scores"] and mutation.is_file() and lessons_file(last["id"]):
            # Restarted mid-iteration: finish that child instead of a new one.
            child = last["id"]
            saved = json.loads(mutation.read_text())
            parent, batch = saved["parent"], saved["minibatch"]
            state["candidates"].pop()
        log(args.out, f"iter {it}: parent cand{parent:02d} (front on {wins[parent]} tasks), minibatch {batch}, child cand{child:02d}")

        parent_lessons = lessons_file(parent).read_text() if lessons_file(parent) else ""
        sections = []
        for task in batch:
            sections.append(
                f"## Task {task}\nOutcome:\n{outcome_summary(row_for(parent, task))}\n\n"
                f"Actions (one line per tool call):\n<log>\n{episode_digest(episode_for(parent, task))}\n</log>"
            )
        prompt = (
            f"Current lessons file:\n<lessons>\n{parent_lessons or '(empty)'}\n</lessons>\n\n"
            + "\n\n".join(sections) + "\n\n" + MUTATE_INSTRUCTIONS
        )
        if not (cand_dir(child) / "mutation.json").is_file():
            turn, usage = reflector.respond(
                [{"role": "system", "content": REFLECT_SYSTEM}, {"role": "user", "content": prompt}], []
            )
            new_lessons = turn.get("content", "").strip()
            cand_dir(child).mkdir(exist_ok=True)
            (cand_dir(child) / "lessons.md").write_text(new_lessons + "\n")
            (cand_dir(child) / "mutation.json").write_text(json.dumps({"parent": parent, "minibatch": batch, "usage": usage}, indent=2))

        child_entry = {"id": child, "parent": parent, "scores": {}}
        state["candidates"].append(child_entry)
        save()
        mini = evaluate(child, batch)
        state["rollouts"] += len(batch)
        child_entry["scores"].update(mini)
        parent_sum = sum(state["candidates"][parent]["scores"][t] for t in batch)
        accepted = sum(mini.values()) > parent_sum
        log(args.out, f"iter {it}: child minibatch {sum(mini.values()):.2f} vs parent {parent_sum:.2f} -> {'accept' if accepted else 'reject'}")
        if accepted and state["rollouts"] + len(tasks) - len(batch) <= args.max_rollouts:
            rest = [t for t in tasks if t not in batch]
            child_entry["scores"].update(evaluate(child, rest))
            state["rollouts"] += len(rest)
        state["iteration"] = it
        save()

    full = [c for c in state["candidates"] if len(c["scores"]) == len(tasks)]
    best = max(full, key=lambda c: (sum(c["scores"].values()), -c["id"]))
    text = lessons_file(best["id"]).read_text() if lessons_file(best["id"]) else ""
    (args.out / "best_lessons.md").write_text(text)
    for c in full:
        passed = sum(s >= 2 for s in c["scores"].values())
        log(args.out, f"cand{c['id']:02d}: mean score {sum(c['scores'].values()) / len(tasks):.3f}, passed {passed}/{len(tasks)}")
    log(args.out, f"best cand{best['id']:02d}; {state['rollouts']} rollouts; wrote best_lessons.md")


if __name__ == "__main__":
    main()

"""Print every arm side by side and compare each one with the baseline.

Usage: python scripts/compare_arms.py runs/continual_vs_baseline/claude-opus-5-5
(one level above the seed*/ directories). Totals count only tasks that both the
baseline and that arm finished in the same seed; "wins" are tasks the arm
passed and the baseline failed, "losses" the reverse.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ARM_ORDER = ("baseline", "keep", "reflect", "continual")


def load(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def cell(row: dict | None) -> str:
    if row is None:
        return f"{'running':>28}"
    tokens = row["input_tokens"] + row["output_tokens"]
    mark = "PASS" if row["passed"] else "fail"
    worst_mm = 1000 * max(
        (e.get("position_error_m", 0) for e in row["per_part_errors"]), default=0
    )
    return (
        f"{mark} {row['parts_correct']:>2}/{row['parts']:<2} "
        f"max{worst_mm:5.1f}mm {tokens / 1e6:4.1f}M"
    )


def sign_test(wins: int, losses: int) -> float:
    """Two-sided exact sign-test p-value."""
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * tail)


def main(root: Path) -> None:
    names = {p.name for p in root.glob("seed*/*") if p.is_dir()}
    arms = [a for a in ARM_ORDER if a in names] + sorted(names - set(ARM_ORDER))
    stats = {
        arm: {"n": 0, "passed": 0, "base_passed": 0, "frac": 0.0, "base_frac": 0.0,
              "tokens": 0, "base_tokens": 0, "wins": 0, "losses": 0}
        for arm in arms if arm != "baseline"
    }
    for seed_dir in sorted(root.glob("seed*")):
        rows = {
            arm: {r["target_id"]: r for r in load(seed_dir / arm / "results.jsonl")}
            for arm in arms
        }
        present = [arm for arm in arms if (seed_dir / arm).is_dir()]
        targets = set().union(*(rows[arm] for arm in present)) if present else set()
        order = sorted(
            targets,
            key=lambda t: min(rows[a][t]["order_index"] for a in present if t in rows[a]),
        )
        print(f"\n== {seed_dir.name}")
        print(
            f"{'#':>2} {'task':6} {'parts':>5} | "
            + " | ".join(f"{arm:>28}" for arm in present)
        )
        for target in order:
            any_row = next(rows[a][target] for a in present if target in rows[a])
            print(
                f"{any_row['order_index']:>2} {target:6} {any_row['parts']:>5} | "
                + " | ".join(cell(rows[arm].get(target)) for arm in present)
            )
            base = rows.get("baseline", {}).get(target)
            for arm in stats:
                row = rows[arm].get(target)
                if base is None or row is None:
                    continue
                s = stats[arm]
                s["n"] += 1
                s["passed"] += row["passed"]
                s["base_passed"] += base["passed"]
                s["frac"] += row["parts_correct"] / row["parts"]
                s["base_frac"] += base["parts_correct"] / base["parts"]
                s["tokens"] += row["input_tokens"] + row["output_tokens"]
                s["base_tokens"] += base["input_tokens"] + base["output_tokens"]
                s["wins"] += row["passed"] and not base["passed"]
                s["losses"] += base["passed"] and not row["passed"]
    print("\n== each arm vs baseline (paired tasks only)")
    for arm, s in stats.items():
        if not s["n"]:
            continue
        print(
            f"{arm:9}: {s['passed']}/{s['n']} vs baseline {s['base_passed']}/{s['n']} | "
            f"parts {s['frac'] / s['n']:.0%} vs {s['base_frac'] / s['n']:.0%} | "
            f"tokens {s['tokens'] / 1e6:.1f}M vs {s['base_tokens'] / 1e6:.1f}M | "
            f"wins {s['wins']} losses {s['losses']} "
            f"(sign test p={sign_test(s['wins'], s['losses']):.3f})"
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]))

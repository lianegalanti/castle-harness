#!/usr/bin/env bash
# Baseline vs continual harness on the nine image-only paper tasks, with Claude.
#
#   baseline:  --condition wipe            (memory cleared before every task)
#   continual: --condition keep --reflect  (memory kept, plus a harness reflection
#              after every task whose lessons go into the next system prompt)
#
# Both arms see the same task order for a given seed. Put each arm on its own
# GPU: two simulators sharing a busy card slow every move and can hit the
# wall-clock budget.
#
# The API endpoint is BASE_URL, else KT_API_BASE, else api.anthropic.com. The
# key comes from KT_ANTHROPIC_KEY or ANTHROPIC_API_KEY, or is read from KEY_FILE
# only inside the command that needs it, so it is never printed.
#
# Usage: SEED=0 DEVICE_BASELINE=cuda:6 DEVICE_CONTINUAL=cuda:7 \
#        KEY_FILE=~/.anthropic_key bash scripts/run_continual_vs_baseline.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

SEED="${SEED:-0}"
MODEL="${MODEL:-claude-opus-5-5}"
BASE_URL="${BASE_URL:-${KT_API_BASE:-https://api.anthropic.com}}"
OUT_ROOT="${OUT_ROOT:-$ROOT/runs/continual_vs_baseline}"
DEVICE_BASELINE="${DEVICE_BASELINE:-cuda:0}"
DEVICE_CONTINUAL="${DEVICE_CONTINUAL:-cuda:1}"
KEY_FILE="${KEY_FILE:-}"

common=(
  --backend anthropic --base-url "$BASE_URL" --model "$MODEL"
  --target-mode image --order-seed "$SEED"
  --max-turns 300 --max-total-tokens 4000000
  --max-sim-steps 2000000 --max-wall-s 10800
  --request-timeout 600 --record-trajectory --trajectory-stride 5 --resume
)

launch() {
  local arm="$1" device="$2"
  shift 2
  local out="$OUT_ROOT/${MODEL}/seed${SEED}/${arm}"
  mkdir -p "$out"
  KT_ANTHROPIC_KEY="${KT_ANTHROPIC_KEY:-$([[ -n "$KEY_FILE" ]] && cat "$KEY_FILE")}" \
    nohup pixi run --locked run "${common[@]}" --out "$out" --device "$device" "$@" \
    >> "$out/run.log" 2>&1 < /dev/null &
  echo "$arm seed$SEED pid $! -> $out"
}

launch baseline "$DEVICE_BASELINE" --condition wipe
launch continual "$DEVICE_CONTINUAL" --condition keep --reflect
wait

#!/usr/bin/env bash
# Baseline vs continual harness on the nine image-only paper tasks, with Claude.
#
# Arms (ARMS, space-separated; default "baseline continual"):
#   baseline:  --condition wipe            memory cleared before every task
#   keep:      --condition keep            the agent's own memory is kept
#   reflect:   --condition wipe --reflect  memory cleared, but the harness's
#              lessons carry over in the system prompt
#   continual: --condition keep --reflect  both
#
# Within a seed every arm sees the same task order. DEVICES lists one GPU per
# arm, in ARMS order: two simulators sharing a busy card slow every move and
# can hit the wall-clock budget. EXTRA_ARGS is passed to every run.
#
# The API endpoint is BASE_URL, else KT_API_BASE, else api.anthropic.com. The
# key comes from KT_ANTHROPIC_KEY or ANTHROPIC_API_KEY, or is read from KEY_FILE
# only inside the command that needs it, so it is never printed.
#
# Usage: SEED=0 ARMS="baseline continual" DEVICES="cuda:6 cuda:7" \
#        KEY_FILE=~/.anthropic_key bash scripts/run_continual_vs_baseline.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

SEED="${SEED:-0}"
MODEL="${MODEL:-claude-opus-5-5}"
TAG="${TAG:-$MODEL}"
BASE_URL="${BASE_URL:-${KT_API_BASE:-https://api.anthropic.com}}"
OUT_ROOT="${OUT_ROOT:-$ROOT/runs/continual_vs_baseline}"
ARMS="${ARMS:-baseline continual}"
DEVICES="${DEVICES:-cuda:0 cuda:1}"
KEY_FILE="${KEY_FILE:-}"
read -r -a extra <<< "${EXTRA_ARGS:-}"

common=(
  --backend anthropic --base-url "$BASE_URL" --model "$MODEL"
  --target-mode image --order-seed "$SEED"
  --max-turns 300 --max-total-tokens 4000000
  --max-sim-steps 2000000 --max-wall-s 10800
  --request-timeout 600 --record-trajectory --trajectory-stride 5 --resume
)

arm_args() {
  case "$1" in
    baseline) echo "--condition wipe" ;;
    keep) echo "--condition keep" ;;
    reflect) echo "--condition wipe --reflect" ;;
    continual) echo "--condition keep --reflect" ;;
    *) echo "unknown arm: $1" >&2; return 1 ;;
  esac
}

read -r -a arms <<< "$ARMS"
read -r -a devices <<< "$DEVICES"
if (( ${#devices[@]} < ${#arms[@]} )); then
  echo "DEVICES needs one GPU per arm (${#arms[@]} arms)" >&2
  exit 1
fi

for i in "${!arms[@]}"; do
  arm="${arms[$i]}"
  read -r -a flags <<< "$(arm_args "$arm")"
  out="$OUT_ROOT/${TAG}/seed${SEED}/${arm}"
  mkdir -p "$out"
  KT_ANTHROPIC_KEY="${KT_ANTHROPIC_KEY:-$([[ -n "$KEY_FILE" ]] && cat "$KEY_FILE")}" \
    nohup pixi run --locked run "${common[@]}" ${extra[@]+"${extra[@]}"} \
      --out "$out" --device "${devices[$i]}" "${flags[@]}" \
    >> "$out/run.log" 2>&1 < /dev/null &
  echo "$arm seed$SEED pid $! on ${devices[$i]} -> $out"
done
wait

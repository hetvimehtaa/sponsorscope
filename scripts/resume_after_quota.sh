#!/usr/bin/env bash
# Waits for the Gemini free-tier daily quota to reset, then finishes Phase 3 and runs Phases 4, 5 and 7.
# Every LLM call is cached, so this is safe to rerun. Usage: nohup caffeinate -i scripts/resume_after_quota.sh START_UTC &
set -u
cd "$(dirname "$0")/.."
START="${1:-}"
LOG=data/cache/resume.log
if [ -n "$START" ]; then
  target=$(date -j -u -f "%Y-%m-%dT%H:%M" "$START" +%s)
  echo "$(date -u +%FT%TZ) waiting until $START UTC" >> "$LOG"
  while [ "$(date -u +%s)" -lt "$target" ]; do sleep 60; done
fi
run() {
  echo "$(date -u +%FT%TZ) START $*" >> "$LOG"
  if make "$@" >> "$LOG" 2>&1; then echo "$(date -u +%FT%TZ) OK $*" >> "$LOG"
  else echo "$(date -u +%FT%TZ) FAIL $*" >> "$LOG"; exit 1; fi
}
run skills
run check-phase3
run compare
run check-phase4
run pay
run check-phase5
run index
run check-phase6
run evaluate
echo "$(date -u +%FT%TZ) ALL DONE" >> "$LOG"

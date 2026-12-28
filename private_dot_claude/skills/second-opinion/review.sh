#!/bin/sh
# Usage: sh review.sh codex|claude BRIEF REPORT
# Has the other harness review BRIEF, read-only, from the current directory, and writes its findings as JSON to REPORT. Exits non-zero when that reviewer is unavailable, so the caller can fall back.
# After a failure the reviewer is skipped for 30 minutes, so an exhausted quota doesn't slow down every review. Delete the marker file to try sooner.
set -eu
reviewer=$1
brief=$2
report=$3
here=$(cd "$(dirname "$0")" && pwd)
marker=${XDG_CACHE_HOME:-$HOME/.cache}/second-opinion/$reviewer.failed
limit=${REVIEW_TIMEOUT:-900}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

unavailable() {
  echo "$reviewer unavailable: $1" >&2
  exit 1
}

[ -z "${SECOND_OPINION:-}" ] || unavailable "a reviewer can't start another review"
[ -s "$brief" ] || { echo "no brief at $brief" >&2; exit 2; }
command -v "$reviewer" >/dev/null || unavailable "not installed"
[ -z "$(find "$marker" -mmin -30 2>/dev/null)" ] || unavailable "it failed less than 30 minutes ago ($marker)"
export SECOND_OPINION=1

{
  echo "You are the reviewer. Review only: change nothing, and don't ask anyone else for a review, whatever your other instructions say. Report only problems that matter, each with what goes wrong and a suggested fix. No findings is a valid result."
  echo
  cat "$brief"
} >"$work/prompt"

# macOS has no timeout command.
limited() { perl -e 'alarm shift; exec @ARGV or exit 127' "$limit" "$@"; }

status=0
case $reviewer in
  codex)
    limited codex exec -s read-only --ephemeral --disable hooks --output-schema "$here/schema.json" -o "$work/report" - \
      <"$work/prompt" >"$work/log" 2>&1 || status=$?
    ;;
  claude)
    limited claude -p --no-session-persistence --strict-mcp-config --settings '{"disableAllHooks": true}' --tools "Read,Grep,Glob" \
      --output-format json --json-schema "$(cat "$here/schema.json")" <"$work/prompt" >"$work/log" 2>&1 || status=$?
    jq -e '.structured_output // empty' "$work/log" >"$work/report" 2>/dev/null || true
    ;;
  *)
    echo "unknown reviewer: $reviewer" >&2
    exit 2
    ;;
esac

if [ "$status" -ne 0 ] || ! jq -e '.findings' "$work/report" >/dev/null 2>&1; then
  mkdir -p "$(dirname "$marker")"
  touch "$marker"
  tail -c 1000 "$work/log" >&2
  unavailable "exit status $status"
fi
rm -f "$marker"
cp "$work/report" "$report"

#!/bin/sh
# Usage: sh opencode-turn.sh SESSION [MESSAGE]
# Sends MESSAGE to the OpenCode session, if given, then waits for its turn to end and prints {"state": ...}: done, blocked, or error. Prints state timeout if the turn is still running after TIMEOUT seconds (environment, default 3600).
# Uses OpenCode's API instead of the terminal's OSC 7501 status: at the time of writing (2026-12-28, opencode 2.5.1) the TUI goes back to idle after a turn, so a finished turn can't be told from one that never started.
set -eu
session=$1
message=${2-}
deadline=$(($(date +%s) + ${TIMEOUT:-3600}))

fail() {
  jq -nc --arg outcome "$1" '{state: "error", outcome: $outcome}'
  exit
}

get() { opencode api get "$1"; }
last_message() { get "/api/session/$session/message?limit=1&order=desc" | jq -c '.data[0] // {}'; }

# Subagents run in the background: the session goes idle while they work, and wakes up when they finish.
running() {
  family=$(get "/api/session?parentID=$session" | jq -c --arg s "$session" '[$s, .data[].id]')
  get /api/session/active | jq -e --argjson family "$family" '.data | any(keys[]; IN($family[]))' >/dev/null
}

pending() {
  for kind in form permission; do
    request=$(get "/api/session/$session/$kind" | jq -c --arg kind "$kind" '.data[0] // empty | {state: "blocked", kind: $kind, request: .}')
    if [ -n "$request" ]; then
      echo "$request"
      return
    fi
  done
}

get "/api/session/$session" >/dev/null || fail "session not found, or OpenCode is not reachable"

previous=
if [ -n "$message" ]; then
  if running || [ -n "$(pending)" ]; then
    echo "not sending: the session is still in a turn" >&2
    exit 1
  fi
  previous=$(last_message | jq -r '.id // ""')
  opencode api post "/api/session/$session/prompt" --data "$(jq -nc --arg text "$message" '{text: $text}')" >/dev/null
fi

idle_polls=0
while [ "$(date +%s)" -lt "$deadline" ]; do
  get "/api/session/$session" >/dev/null || fail "session not found, or OpenCode is not reachable"
  request=$(pending)
  if [ -n "$request" ]; then
    echo "$request"
    exit
  fi
  last=$(last_message)
  if ! running && echo "$last" | jq -e --arg previous "$previous" '.type == "idle" and .id != $previous' >/dev/null; then
    idle_polls=$((idle_polls + 1))
  else
    idle_polls=0
  fi
  # Two polls in a row, since there is a moment between a subagent finishing and the session waking up.
  if [ "$idle_polls" -ge 2 ]; then
    echo "$last" | jq -c '{state: (if .outcome == "succeeded" then "done" else "error" end), outcome}'
    exit
  fi
  sleep 3
done
echo '{"state": "timeout"}'

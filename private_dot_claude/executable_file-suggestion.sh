#!/bin/bash
# @ file picker for Claude Code: like the built-in one, but includes gitignored files (.env, local config) while skipping bulky generated directories.
query=$(jq -r '.query // ""')
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

{
  if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    # Tracked plus untracked, ignored ones included (no --exclude-standard).
    git ls-files --cached --others
  else
    find . -type f -not -path './.git/*' | sed 's|^\./||'
  fi
} |
  grep -vE '(^|/)(\.git|node_modules|tmp|log|coverage|storage|vendor/bundle|public/assets|public/packs|app/assets/builds)/' |
  "$HOME/.fzf/bin/fzf" --filter "$query" |
  head -15

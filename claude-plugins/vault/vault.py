#!/usr/bin/env python3
"""Compatibility launcher for Claude Code, Codex and OpenCode vault hooks."""
import os, sys
from pathlib import Path


if __name__ == "__main__" and sys.argv[1:] in (["session-start"], ["stop"], ["check-area"]):
    # Source hooks use the source tool. Cached plugins use the installed tool.
    tool = Path(__file__).resolve().parents[2] / "dot_local/bin/executable_knowledge"
    if not tool.is_file():
        tool = Path.home() / ".local/bin/knowledge"
    if tool.is_file():
        try:
            os.execv(sys.executable, [sys.executable, str(tool), *sys.argv[1:]])
        except OSError:
            pass

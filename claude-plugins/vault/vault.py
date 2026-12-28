#!/usr/bin/env python3
# Vault memory hooks: plain Markdown files, no server. The rules for writing the vault live in MEMORY.md next to this file.
#   vault.py session-start  (SessionStart) prints those rules, then the system notes, open tasks and log tail for the repo at cwd.
#   vault.py stop           (Stop) blocks once per commit made this session that the repo log doesn't mention yet.
# When the vault is a git checkout, session-start pulls it and stop commits, rebases and pushes it.
#   vault.py check-area     (PostToolUse on Write/Edit) warns when an edited Area note is oversized or carries history.
# Stdlib only, so it runs on whatever python3 the machine has. Fails open: session-start always prints the rules and turns a failed optional step into a warning; any other unexpected error prints nothing.
import json, os, re, socket, subprocess, sys, time
from pathlib import Path

VAULT = Path(os.environ.get("VAULT_PATH", "~/.local/share/llmvault")).expanduser()
STATE = Path(os.environ.get("VAULT_HOOK_STATE", "~/.cache/claude-vault-hooks")).expanduser()
LOG_TAIL = 5
AREA_NOTE_LIMIT = 6000  # bytes; Area notes are injected whole, so they must stay current-state only
SYNC_TIMEOUT = 8  # seconds per git call; the hook timeouts in hooks/hooks.json leave room for pull plus push
RULES = Path(__file__).resolve().with_name("MEMORY.md")
# History markers: a dated heading, or an inline "(conversation 2026-10-26)" / "(decided ...)" provenance note.
HISTORY = re.compile(r"^#+ .*\b20\d\d-\d\d.*$|\((?:conversation|decided)\b[^)]*\b20\d\d-\d\d[^)]*\)", re.M)


def area_problems(note, text):
    problems = []
    size = len(text.encode())
    if size > AREA_NOTE_LIMIT:
        problems.append(f"Areas/{note.name} is {size} bytes (limit {AREA_NOTE_LIMIT}).")
    markers = HISTORY.findall(text)
    if markers:
        problems.append(f"Areas/{note.name} carries history: " + "; ".join(markers))
    if not problems:
        return None
    return ("Warning: " + " ".join(problems) + " Area notes hold current state only: rewrite the affected lines, "
            "put what happened in the Log line, why in a Resources/ decision note, provenance in `source:`.")


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n?", text, re.S)
    fields = {}
    for line in (m.group(1) if m else "").splitlines():
        k, sep, v = line.partition(":")
        if sep and not line.startswith((" ", "-")):
            fields[k.strip()] = v.strip().strip("'\"")
    return fields


def path_list(value):
    return [Path(p.strip().strip("'\"")).expanduser() for p in value.strip("[]").split(",") if p.strip()]


def git(cwd, *args):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def vault_git(*args):
    r = subprocess.run(["git", "-C", str(VAULT), *args], capture_output=True, text=True, timeout=SYNC_TIMEOUT)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def sync_vault(push):
    """Pulls the vault; with push, first commits local changes and afterwards pushes. Returns a warning or None."""
    if not (VAULT / ".git").exists():
        return None
    try:
        if push:
            vault_git("add", "-A")
            if not vault_git("diff", "--cached", "--quiet")[0]:
                ok, out = vault_git("commit", "-q", "-m", f"Sync from {socket.gethostname()}")
                if not ok:
                    return f"Vault commit failed: {out}"
            ok, ahead = vault_git("rev-list", "--count", "@{u}..HEAD")
            if ok and ahead == "0":
                return None
        ok, out = vault_git("pull", "--rebase", "--autostash", "--quiet")
        if not ok:
            vault_git("rebase", "--abort")
            return f"Vault pull failed; local commits stay unpushed until it is resolved by hand in {VAULT}: {out}"
        if push:
            ok, out = vault_git("push", "--quiet")
            if not ok:
                return f"Vault push failed: {out}"
    except subprocess.TimeoutExpired:
        return "Vault sync timed out; the next stop retries it."
    return None


def repo_name(cwd):
    # The main checkout's name, so worktrees share one log.
    common = git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(common).parent.name if common else None


def area_notes(cwd, repo):
    found = []
    for note in sorted((VAULT / "Areas").glob("*.md")):
        paths = path_list(frontmatter(note.read_text()).get("path", ""))
        if note.stem == repo or any(cwd == p or p in cwd.parents for p in paths):
            found.append(note)
    return found


def repo_keeps_knowledge(cwd):
    # A folder in the repo, or a link to a separate knowledge repo. The cwd can also be inside that knowledge repo.
    root = git(cwd, "rev-parse", "--show-toplevel")
    return bool(root) and (Path(root).name == ".knowledge" or (Path(root) / ".knowledge").is_dir())


def linked_instructions(cwd):
    # Claude Code silently skips an AGENTS.md that links outside the repo. Other harnesses follow the link.
    # Only for links made on this machine: a tracked one came with the repo and could point anywhere.
    root = Path(git(cwd, "rev-parse", "--show-toplevel"))
    agents = root / ".knowledge/AGENTS.md"
    if not (root / ".knowledge").is_symlink() or git(root, "ls-files", "--", ".knowledge") or not agents.is_file():
        return None
    return f"## Project instructions: {agents.resolve()}\n{agents.read_text().strip()}"


def open_tasks(stems):
    links = {f"[[{s}]]" for s in stems}
    tasks = []
    for note in sorted((VAULT / "Projects").glob("*.md")):
        fm = frontmatter(note.read_text())
        if fm.get("area") in links and fm.get("status") in ("active", "draft"):
            summary = f": {fm['summary']}" if fm.get("summary") else ""
            tasks.append(f"- Projects/{note.name} ({fm.get('title', note.stem)}){summary}")
    return tasks


def session_start(data):
    # The rules come first and don't depend on the optional steps below; those report their own failures.
    out = [
        RULES.read_text().strip(),
        f"Vault writing guide: {RULES.with_name('WRITING.md')}",
        f"# Vault: {VAULT}",
    ]
    try:
        track_session(data)
    except Exception as e:
        out.append(f"Warning: commit tracking is off for this session, so Stop won't remind you to log commits: {e!r}")
    try:
        warning = sync_vault(push=False)
    except Exception as e:
        warning = f"Warning: vault pull failed: {e!r}"
    if warning:
        out.append(warning)
    try:
        out += vault_context(Path(data.get("cwd") or os.getcwd()).resolve())
    except Exception as e:
        out.append(f"Warning: vault notes could not be loaded; search {VAULT} by hand: {e!r}")
    return "\n\n".join(out)


def track_session(data):
    if not data.get("session_id"):
        return
    STATE.mkdir(parents=True, exist_ok=True)
    state = STATE / data["session_id"]
    if not state.exists():
        state.write_text(json.dumps({"started": int(time.time()), "nagged": []}))


def vault_context(cwd):
    repo = repo_name(cwd)
    out = []
    areas = area_notes(cwd, repo)
    if areas:
        for note in areas:
            text = note.read_text().strip()
            out.append(f"## System note: Areas/{note.name}\n{text}")
            warning = area_problems(note, text)
            if warning:
                out.append(warning)
    if repo_keeps_knowledge(cwd):
        out.append("This repo keeps its own knowledge in .knowledge/: follow its AGENTS.md. Don't write its facts, decisions, tasks or session log to the vault.")
        instructions = linked_instructions(cwd)
        return out + [instructions] if instructions else out
    if areas:
        tasks = open_tasks([n.stem for n in areas])
        out.append("## Open tasks\n" + ("\n".join(tasks) if tasks else "(none)"))
    else:
        stems = ", ".join(n.stem for n in sorted((VAULT / "Areas").glob("*.md")))
        out.append(f"No system note covers {cwd}. Areas: {stems}")
    log = VAULT / "Log" / f"{repo}-log.md"
    if repo and log.exists():
        entries = [l for l in log.read_text().splitlines() if l.startswith("- [")]
        out.append(f"## Recent log: Log/{log.name}\n" + "\n".join(entries[-LOG_TAIL:]))
    return out


def stop(data):
    nag = unlogged_commits(data)
    warning = sync_vault(push=True)
    if not warning:
        return nag
    result = json.loads(nag) if nag else {}
    result["systemMessage"] = warning
    return json.dumps(result)


def unlogged_commits(data):
    if data.get("stop_hook_active") or not data.get("session_id"):
        return None
    state_file = STATE / data["session_id"]
    cwd = Path(data.get("cwd") or os.getcwd()).resolve()
    repo = repo_name(cwd)
    vault = VAULT.resolve()
    # The vault's own commits are sync commits, not work to log.
    if not repo or not state_file.exists() or cwd == vault or vault in cwd.parents:
        return None
    if repo_keeps_knowledge(cwd):
        return None
    state = json.loads(state_file.read_text())
    email = git(cwd, "config", "user.email") or ""
    shas = (git(cwd, "log", "--branches", f"--author={email}", f"--since=@{state['started']}", "--format=%h") or "").split()
    log = VAULT / "Log" / f"{repo}-log.md"
    logged = log.read_text() if log.exists() else ""
    missing = [s for s in shas if s[:7] not in logged and s not in state["nagged"]]
    if not missing:
        return None
    state["nagged"] += missing
    state_file.write_text(json.dumps(state))
    reason = (f"Commits from this session are not in Log/{repo}-log.md: {', '.join(missing)}. "
              "If the session's work is done, append one log line using the vault writing guide at the path printed at session start; "
              "otherwise carry on. This reminder fires once per commit.")
    return json.dumps({"decision": "block", "reason": reason})


def check_area(data):
    # Resolve both sides: the vault is reached through a symlink, and file_path may use either spelling.
    note = Path(data.get("tool_input", {}).get("file_path", "")).expanduser().resolve()
    if note.suffix != ".md" or note.parent != (VAULT / "Areas").resolve() or not note.exists():
        return None
    warning = area_problems(note, note.read_text().strip())
    if not warning:
        return None
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": warning}})


def main():
    try:
        data = json.loads(sys.stdin.read() or "{}")
        result = {"session-start": session_start, "stop": stop, "check-area": check_area}[sys.argv[1]](data)
    except Exception:
        return
    if result:
        print(result)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# Run: python3 ~/.claude/hooks/test_vault.py
import json, os, subprocess, sys, tempfile, time, unittest
from pathlib import Path

HOOK = Path(__file__).with_name("vault.py")


def note(path, fields, body=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = "\n".join(f"{k}: {v}" for k, v in fields.items())
    path.write_text(f"---\n{lines}\n---\n{body}")


class VaultHooks(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.vault, self.state, self.repo = tmp / "vault", tmp / "state", tmp / "code" / "shop"
        note(self.vault / "Areas/shop-app.md", {"title": "Shop", "status": "active", "path": f"[{self.repo}]"}, "Shop current state.\n")
        note(self.vault / "Areas/other.md", {"title": "Other", "status": "active"})
        note(self.vault / "Projects/shop-open.md", {"title": "Open thing", "status": "active", "area": "'[[shop-app]]'", "summary": "Do it"})
        note(self.vault / "Projects/shop-parked.md", {"title": "Parked", "status": "backlog", "area": "'[[shop-app]]'"})
        note(self.vault / "Log/shop-log.md", {"title": "Log", "status": "active"}, "\n- [2026-12-01] old entry | commits: aaaaaaa\n")
        self.repo.mkdir(parents=True)
        self.git("init", "-q")
        self.git("config", "user.email", "me@example.com")
        self.git("config", "user.name", "Me")
        (self.repo / "sub").mkdir()

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self):
        self.git("commit", "-q", "--allow-empty", "-m", "x")
        return self.git("rev-parse", "--short=7", "HEAD")

    def run_hook(self, mode, cwd, **data):
        env = {**os.environ, "VAULT_PATH": str(self.vault), "VAULT_HOOK_STATE": str(self.state)}
        payload = json.dumps({"session_id": "s1", "cwd": str(cwd), **data})
        return subprocess.run([sys.executable, HOOK, mode], input=payload, env=env, capture_output=True, text=True).stdout

    def test_session_start_shows_area_open_tasks_and_log_tail(self):
        out = self.run_hook("session-start", self.repo / "sub")
        self.assertIn("Shop current state.", out)
        self.assertIn("Projects/shop-open.md (Open thing): Do it", out)
        self.assertNotIn("Parked", out)
        self.assertIn("old entry", out)

    def test_session_start_flags_oversized_area_note(self):
        self.assertNotIn("Warning:", self.run_hook("session-start", self.repo))
        note(self.vault / "Areas/shop-app.md", {"title": "Shop", "status": "active", "path": f"[{self.repo}]"}, "x" * 6000)
        out = self.run_hook("session-start", self.repo)
        self.assertIn("Warning: Areas/shop-app.md is", out)

    def check_area(self, path):
        out = self.run_hook("check-area", self.repo, tool_name="Edit", tool_input={"file_path": str(path)})
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""

    def test_check_area_passes_clean_area_note(self):
        self.assertEqual(self.check_area(self.vault / "Areas/shop-app.md"), "")

    def test_check_area_flags_history_in_area_note(self):
        body = "## Setup (conversation 2026-10-26)\n\nRuns on X (decided 2026-11-02).\n" + "x" * 6000
        note(self.vault / "Areas/shop-app.md", {"title": "Shop", "status": "active"}, body)
        warning = self.check_area(self.vault / "Areas/shop-app.md")
        self.assertIn("bytes (limit 6000)", warning)
        self.assertIn("## Setup (conversation 2026-10-26)", warning)
        self.assertIn("(decided 2026-11-02)", warning)

    def test_check_area_ignores_notes_outside_areas(self):
        note(self.vault / "Resources/r.md", {"title": "R"}, "## Old (conversation 2026-10-26)\n")
        self.assertEqual(self.check_area(self.vault / "Resources/r.md"), "")

    def test_session_start_outside_any_area_lists_areas(self):
        out = self.run_hook("session-start", self.repo.parent)
        self.assertIn("No system note covers", out)
        self.assertIn("other, shop-app", out)

    def test_stop_blocks_once_per_unlogged_commit_of_this_session(self):
        before = self.commit()
        time.sleep(1.1)
        self.run_hook("session-start", self.repo)
        sha = self.commit()
        first = json.loads(self.run_hook("stop", self.repo))
        self.assertEqual(first["decision"], "block")
        self.assertIn(sha, first["reason"])
        self.assertNotIn(before, first["reason"])
        self.assertEqual(self.run_hook("stop", self.repo), "")

    def test_stop_passes_when_commit_is_logged(self):
        self.run_hook("session-start", self.repo)
        sha = self.commit()
        with open(self.vault / "Log/shop-log.md", "a") as f:
            f.write(f"- [2026-12-03] did it | commits: {sha}\n")
        self.assertEqual(self.run_hook("stop", self.repo), "")

    def test_stop_respects_stop_hook_active(self):
        self.run_hook("session-start", self.repo)
        self.commit()
        self.assertEqual(self.run_hook("stop", self.repo, stop_hook_active=True), "")

    def test_garbage_input_fails_open(self):
        r = subprocess.run([sys.executable, HOOK, "stop"], input="not json", capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()

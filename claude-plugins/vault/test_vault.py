#!/usr/bin/env python3
# Run: python3 test_vault.py
import json, os, shutil, subprocess, sys, tempfile, time, unittest
from pathlib import Path

HOOK = Path(__file__).with_name("vault.py")
TOOL = HOOK.resolve().parents[2] / "dot_local/bin/executable_knowledge"


def git_in(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def identify(clone):
    git_in(clone, "config", "user.email", "me@example.com")
    git_in(clone, "config", "user.name", "Me")


def note(path, fields, body=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = "\n".join(f"{k}: {v}" for k, v in fields.items())
    path.write_text(f"---\n{lines}\n---\n{body}")


class VaultHooks(unittest.TestCase):
    def setUp(self):
        self.tmp = tmp = Path(tempfile.mkdtemp()).resolve()  # macOS links /var to /private/var; the hook resolves cwd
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

    def run_hook(self, mode, cwd, vault=None, tool=TOOL, **data):
        env = {**os.environ, "VAULT_PATH": str(vault or self.vault), "VAULT_HOOK_STATE": str(self.state)}
        payload = json.dumps({"session_id": "s1", "cwd": str(cwd), **data})
        result = subprocess.run([sys.executable, tool, mode], input=payload, env=env, capture_output=True, text=True, check=True)
        self.assertEqual(result.stderr, "")
        return result.stdout

    def test_session_start_shows_area_open_tasks_and_log_tail(self):
        out = self.run_hook("session-start", self.repo / "sub")
        self.assertIn("Shop current state.", out)
        self.assertIn("Projects/shop-open.md (Open thing): Do it", out)
        self.assertNotIn("Parked", out)
        self.assertIn("old entry", out)

    def test_session_start_prints_vault_rules_and_points_to_writing_guide(self):
        rules = HOOK.with_name("MEMORY.md").read_text().strip()
        guide = HOOK.resolve().with_name("WRITING.md")
        for cwd in (self.repo, self.tmp):
            with self.subTest(cwd=cwd):
                out = self.run_hook("session-start", cwd)
                self.assertIn(rules, out)
                self.assertIn(str(guide), out)
                self.assertNotIn(guide.read_text().strip(), out)

    def test_source_shim_passes_hook_input_to_knowledge(self):
        out = self.run_hook("session-start", self.repo, tool=HOOK)
        self.assertIn("Shop current state.", out)
        self.assertTrue((self.state / "s1").is_file())

    def test_cached_plugin_shim_uses_installed_knowledge(self):
        home = self.tmp / "home"
        shim = home / ".claude/plugins/cache/dotfiles/vault/1.4.0/vault.py"
        installed = home / ".local/bin/knowledge"
        docs = home / ".local/share/knowledge-vault"
        for path in (shim, installed, docs):
            path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HOOK, shim)
        shutil.copyfile(TOOL, installed)
        docs.symlink_to(HOOK.resolve().parent, target_is_directory=True)
        env = {**os.environ, "HOME": str(home), "VAULT_PATH": str(self.vault), "VAULT_HOOK_STATE": str(self.state)}
        payload = json.dumps({"cwd": str(self.repo), "session_id": "s1"})
        result = subprocess.run([sys.executable, shim, "session-start"], input=payload, env=env, capture_output=True, text=True, check=True)
        self.assertEqual(result.stderr, "")
        self.assertIn(HOOK.with_name("MEMORY.md").read_text().strip(), result.stdout)
        self.assertIn("Shop current state.", result.stdout)
        self.assertTrue((self.state / "s1").is_file())

    def test_session_start_prints_rules_and_warns_when_state_is_unusable(self):
        self.state.write_text("a file where the state directory should be")
        out = self.run_hook("session-start", self.repo)
        self.assertIn(HOOK.with_name("MEMORY.md").read_text().strip(), out)
        self.assertIn("Shop current state.", out)
        self.assertIn("Warning: commit tracking is off", out)

    def test_session_start_prints_rules_and_warns_when_vault_context_fails(self):
        (self.vault / "Areas/broken.md").mkdir()
        out = self.run_hook("session-start", self.repo)
        self.assertIn(HOOK.with_name("MEMORY.md").read_text().strip(), out)
        self.assertIn("Warning: vault notes could not be loaded", out)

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

    def keep_knowledge_in_repo(self):
        (self.repo / ".knowledge").mkdir()

    def test_session_start_points_to_repo_knowledge(self):
        self.keep_knowledge_in_repo()
        out = self.run_hook("session-start", self.repo / "sub")
        self.assertIn("This repo keeps its own knowledge", out)
        self.assertIn("Shop current state.", out)
        self.assertNotIn("Open tasks", out)
        self.assertNotIn("old entry", out)

    def test_session_start_points_to_repo_knowledge_without_an_area_note(self):
        self.keep_knowledge_in_repo()
        (self.vault / "Areas/shop-app.md").unlink()
        out = self.run_hook("session-start", self.repo)
        self.assertIn("This repo keeps its own knowledge", out)
        self.assertNotIn("No system note covers", out)

    def link_knowledge(self):
        note(self.tmp / "know/AGENTS.md", {"covers": "[x]"}, "Linked instructions.\n")
        (self.repo / ".knowledge").symlink_to(self.tmp / "know")

    def test_session_start_prints_linked_instructions(self):
        self.link_knowledge()
        self.assertIn("Linked instructions.", self.run_hook("session-start", self.repo / "sub"))

    def test_session_start_ignores_a_link_that_came_with_the_repo(self):
        self.link_knowledge()
        self.git("add", ".knowledge")
        self.assertNotIn("Linked instructions.", self.run_hook("session-start", self.repo))

    def test_session_start_does_not_repeat_instructions_kept_in_the_repo(self):
        note(self.repo / ".knowledge/AGENTS.md", {}, "In-repo instructions.\n")
        self.assertNotIn("In-repo instructions.", self.run_hook("session-start", self.repo))

    def test_stop_does_not_ask_for_a_log_line_when_the_repo_keeps_its_knowledge(self):
        self.keep_knowledge_in_repo()
        self.run_hook("session-start", self.repo)
        self.commit()
        self.assertEqual(self.run_hook("stop", self.repo), "")

    def test_stop_does_not_ask_for_a_log_line_inside_the_knowledge_repo(self):
        self.keep_knowledge_in_repo()
        know = self.repo / ".knowledge"
        git_in(know, "init", "-q")
        identify(know)
        (know / "tasks").mkdir()
        self.run_hook("session-start", self.repo)
        git_in(know, "commit", "-q", "--allow-empty", "-m", "x")
        self.assertEqual(self.run_hook("stop", know), "")
        self.assertEqual(self.run_hook("stop", know / "tasks"), "")

    def synced_vaults(self):
        """Turns self.vault into a clone of a bare remote and returns the remote and a second clone."""
        remote, other = self.tmp / "remote.git", self.tmp / "other"
        git_in(self.tmp, "init", "-q", "--bare", "-b", "main", str(remote))
        git_in(self.vault, "init", "-q", "-b", "main")
        identify(self.vault)
        (self.vault / ".gitattributes").write_text("Log/*.md merge=union\n")
        git_in(self.vault, "add", "-A")
        git_in(self.vault, "commit", "-q", "-m", "import")
        git_in(self.vault, "remote", "add", "origin", str(remote))
        git_in(self.vault, "push", "-q", "-u", "origin", "main")
        git_in(self.tmp, "clone", "-q", str(remote), str(other))
        identify(other)
        return remote, other

    def test_stop_commits_and_pushes_vault_changes(self):
        remote, _ = self.synced_vaults()
        (self.vault / "Areas/other.md").write_text("changed\n")
        self.assertEqual(self.run_hook("stop", self.tmp), "")
        self.assertEqual(git_in(remote, "show", "main:Areas/other.md"), "changed")
        self.assertEqual(git_in(self.vault, "status", "--porcelain"), "")

    def test_session_start_pulls_vault(self):
        _, other = self.synced_vaults()
        (other / "Areas/other.md").write_text("from elsewhere\n")
        self.run_hook("stop", self.tmp, vault=other)
        self.run_hook("session-start", self.tmp)
        self.assertEqual((self.vault / "Areas/other.md").read_text(), "from elsewhere\n")

    def test_context_displays_local_notes_without_syncing_or_tracking(self):
        _, other = self.synced_vaults()
        (other / "Areas/shop-app.md").write_text("from elsewhere\n")
        self.run_hook("stop", self.tmp, vault=other)
        env = {**os.environ, "VAULT_PATH": str(self.vault), "VAULT_HOOK_STATE": str(self.state)}
        result = subprocess.run([sys.executable, TOOL, "context"], cwd=self.repo / "sub", env=env, capture_output=True, text=True, check=True)
        self.assertIn("Shop current state.", result.stdout)
        self.assertIn("Open thing", result.stdout)
        self.assertFalse(self.state.exists())
        self.assertIn("Shop current state.", (self.vault / "Areas/shop-app.md").read_text())

    def test_concurrent_log_appends_both_land(self):
        remote, other = self.synced_vaults()
        for clone, line in ((other, "- [2026-12-07] from other\n"), (self.vault, "- [2026-12-07] from here\n")):
            with open(clone / "Log/shop-log.md", "a") as f:
                f.write(line)
        self.run_hook("stop", self.tmp, vault=other)
        self.assertEqual(self.run_hook("stop", self.tmp), "")
        log = git_in(remote, "show", "main:Log/shop-log.md")
        self.assertIn("from other", log)
        self.assertIn("from here", log)

    def test_stop_reports_conflict_and_keeps_local_commit(self):
        _, other = self.synced_vaults()
        (other / "Areas/other.md").write_text("theirs\n")
        self.run_hook("stop", self.tmp, vault=other)
        (self.vault / "Areas/other.md").write_text("ours\n")
        out = json.loads(self.run_hook("stop", self.tmp))
        self.assertIn("Vault pull failed", out["systemMessage"])
        self.assertNotIn("decision", out)
        self.assertFalse((self.vault / ".git/rebase-merge").exists())
        self.assertEqual((self.vault / "Areas/other.md").read_text(), "ours\n")
        self.assertEqual(git_in(self.vault, "rev-list", "--count", "@{u}..HEAD"), "1")

    def test_stop_does_not_nag_about_vault_sync_commits(self):
        self.synced_vaults()
        self.run_hook("session-start", self.vault)
        (self.vault / "Areas/other.md").write_text("changed\n")
        self.assertEqual(self.run_hook("stop", self.vault), "")
        self.assertEqual(self.run_hook("stop", self.vault), "")

    def test_garbage_input_fails_open(self):
        r = subprocess.run([sys.executable, TOOL, "stop"], input="not json", capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()

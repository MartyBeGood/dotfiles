#!/usr/bin/env python3
# Run: python3 tests/test_knowledge.py
import os, subprocess, sys, tempfile, unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "dot_local/bin/executable_knowledge"


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def write(root, path, text):
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(text)


def commit(root, message="x"):
    git(root, "add", "-A")
    r = subprocess.run(["git", "commit", "-qm", message], cwd=root, check=True, capture_output=True, text=True)
    return r.stdout + r.stderr


class Knowledge(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.work, self.remote = self.tmp / "my shop", self.tmp / "notes.git"
        self.know = self.work / ".knowledge"
        write(self.tmp, "bin/mise", f'#!/bin/sh\necho "$PWD $@" >> "{self.tmp}/mise.log"\n')
        (self.tmp / "bin/mise").chmod(0o755)
        self.repo(self.work)
        write(self.work, "app/models/cart.rb", "1\n")
        write(self.work, "lib/tool.rb", "1\n")
        commit(self.work)
        seed = self.repo(self.tmp / "seed")
        write(seed, "AGENTS.md", "# Shop\n")
        write(seed, "architecture.md", "---\ncovers: [app/**]\n---\n\n# Architecture\n")
        write(seed, "skills/demo/SKILL.md", "demo\n")
        commit(seed)
        git(self.tmp, "clone", "-q", "--bare", str(seed), str(self.remote))

    def repo(self, path):
        path.mkdir(exist_ok=True)
        git(path, "init", "-q", "-b", "main")
        self.identify(path)
        return path

    def identify(self, path):
        git(path, "config", "user.email", "me@example.com")
        git(path, "config", "user.name", "Me")

    def run_tool(self, *args, cwd=None):
        env = {**os.environ, "PATH": f"{self.tmp}/bin:{os.environ['PATH']}"}
        r = subprocess.run([sys.executable, TOOL, *map(str, args)], cwd=cwd or self.work, capture_output=True, text=True, env=env)
        return r.returncode, r.stdout + r.stderr

    def clone(self):
        code, out = self.run_tool("clone", self.remote)
        self.assertEqual(code, 0, out)
        self.identify(self.know)

    def save_notes(self):
        commit(self.know)
        git(self.know, "push", "-q")

    def verify(self):
        code, out = self.run_tool("verify", "architecture.md")
        self.assertEqual(code, 0, out)
        self.save_notes()

    # clone, init and link

    def assert_linked(self, root):
        self.assertEqual((root / "AGENTS.md").read_text(), "# Shop\n")
        for skills in (".agents/skills", ".claude/skills"):
            self.assertEqual((root / skills / "demo/SKILL.md").read_text(), "demo\n")
        self.assertEqual(git(root, "status", "--porcelain"), "")

    def test_clone_makes_notes_reachable_and_keeps_the_work_repo_clean(self):
        self.clone()
        self.assertFalse(self.know.is_symlink())
        self.assert_linked(self.work)
        self.assertIn(f"{self.know} run setup", (self.tmp / "mise.log").read_text())
        git(self.work, "add", "-A")
        self.assertEqual(git(self.work, "diff", "--cached", "--name-only"), "")

    def test_clone_rejects_a_repo_without_agents_md(self):
        code, out = self.run_tool("clone", self.work)
        self.assertEqual(code, 1)
        self.assertIn("AGENTS.md", out)
        self.assertFalse(self.know.exists())

    def test_failed_clone_leaves_nothing_behind(self):
        self.assertEqual(self.run_tool("clone", self.tmp / "missing.git")[0], 1)
        self.assertFalse(self.know.exists())
        self.assertFalse((self.work / "AGENTS.md").is_symlink())

    def test_init_creates_notes_that_pass_their_own_check(self):
        code, out = self.run_tool("init")
        self.assertEqual(code, 0, out)
        self.assertIn(f"{self.know} run setup", (self.tmp / "mise.log").read_text())
        self.assertEqual(self.run_tool("check", cwd=self.know), (0, ""))
        self.assertEqual((self.work / "AGENTS.md").read_text(), (self.know / "AGENTS.md").read_text())
        self.assertEqual(git(self.work, "status", "--porcelain"), "")
        self.assertEqual(git(self.know, "remote"), "")

    def test_init_and_clone_refuse_existing_notes(self):
        write(self.know, "AGENTS.md", "in-repo\n")
        for args in (["init"], ["clone", self.remote], ["link"]):
            with self.subTest(args=args):
                code, out = self.run_tool(*args)
                self.assertEqual(code, 1)
                self.assertIn(".knowledge", out)
        self.assertEqual((self.know / "AGENTS.md").read_text(), "in-repo\n")
        self.assertFalse(os.path.lexists(self.work / "AGENTS.md"))

    def test_link_twice_changes_nothing(self):
        self.clone()
        files = self.work / ".git/info/exclude", self.work / ".git/config"
        before = [f.read_text() for f in files]
        self.assertEqual(self.run_tool("link"), (0, ""))
        self.assertEqual([f.read_text() for f in files], before)

    def test_link_restores_links_after_git_clean(self):
        self.clone()
        git(self.work, "clean", "-fdxq")
        self.assertTrue(self.know.is_dir())
        self.assertFalse(os.path.lexists(self.work / "AGENTS.md"))
        self.assertEqual(self.run_tool("link"), (0, ""))
        self.assert_linked(self.work)

    def test_existing_files_are_never_replaced(self):
        write(self.work, "AGENTS.md", "theirs\n")
        write(self.work, ".claude/skills/team/SKILL.md", "team\n")
        code, out = self.run_tool("clone", self.remote)
        self.assertEqual(code, 1)
        self.assertIn("AGENTS.md", out)
        self.assertIn(".claude/skills", out)
        self.assertEqual((self.work / "AGENTS.md").read_text(), "theirs\n")
        self.assertEqual((self.work / ".claude/skills/team/SKILL.md").read_text(), "team\n")
        self.assertTrue((self.work / ".agents/skills").is_symlink())
        # Their files must stay visible to git.
        self.assertIn("AGENTS.md", git(self.work, "status", "--porcelain"))

    def test_warns_about_files_that_shadow_agents_md(self):
        write(self.work, "CLAUDE.local.md", "x\n")
        self.assertIn("CLAUDE.local.md", self.run_tool("clone", self.remote)[1])

    def test_worktree_shares_the_notes_of_the_main_checkout(self):
        self.clone()
        wt = self.tmp / "wt"
        git(self.work, "worktree", "add", "-q", str(wt), "-b", "wt")
        self.assertEqual((wt / ".knowledge").resolve(), self.know)
        self.assert_linked(wt)

    def test_clone_from_a_worktree_puts_the_notes_in_the_main_checkout(self):
        wt = self.tmp / "wt"
        git(self.work, "worktree", "add", "-q", str(wt), "-b", "wt")
        code, out = self.run_tool("clone", self.remote, cwd=wt)
        self.assertEqual(code, 0, out)
        self.assertFalse(self.know.is_symlink())
        self.assertEqual((wt / ".knowledge").resolve(), self.know)
        self.assert_linked(wt)
        self.assert_linked(self.work)

    # status and verify

    def test_never_verified_doc_is_stale(self):
        self.clone()
        code, out = self.run_tool("status")
        self.assertEqual(code, 1)
        self.assertIn("architecture.md", out)
        self.assertIn("knowledge verify architecture.md", out)

    def test_verify_records_head_and_keeps_the_rest(self):
        self.clone()
        self.verify()
        head = git(self.work, "rev-parse", "HEAD")
        self.assertEqual((self.know / "architecture.md").read_text(), f"---\ncovers: [app/**]\nverified: {head}\n---\n\n# Architecture\n")
        self.assertEqual(self.run_tool("status"), (0, ""))

    def test_verify_rejects_docs_without_covers_and_outside_paths(self):
        self.clone()
        write(self.know, "notes.md", "# Notes\n")
        for bad in ("notes.md", "missing.md", "../app/models/cart.rb"):
            with self.subTest(bad=bad):
                self.assertEqual(self.run_tool("verify", bad)[0], 1)
        self.assertEqual((self.know / "notes.md").read_text(), "# Notes\n")

    def test_commit_reports_docs_it_made_stale(self):
        self.clone()
        self.verify()
        write(self.work, "lib/tool.rb", "2\n")
        self.assertNotIn("architecture.md", commit(self.work))
        write(self.work, "app/models/cart.rb", "2\n")
        out = commit(self.work)
        self.assertIn("architecture.md", out)
        self.assertIn("app/models/cart.rb", out)
        self.verify()
        self.assertEqual(self.run_tool("status"), (0, ""))

    def test_pull_reports_docs_that_colleagues_made_stale(self):
        self.clone()
        self.verify()
        git(self.tmp, "clone", "-q", str(self.work), "theirs")
        theirs = self.tmp / "theirs"
        git(theirs, "config", "user.email", "them@example.com")
        git(theirs, "config", "user.name", "Them")
        write(theirs, "app/models/cart.rb", "3\n")
        commit(theirs)
        r = subprocess.run(["git", "pull", "-q", "--ff-only", str(theirs), "main"], cwd=self.work, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("app/models/cart.rb", r.stdout + r.stderr)

    def test_unknown_commit_and_dead_pattern_are_reported(self):
        self.clone()
        write(self.know, "architecture.md", f"---\ncovers: [app/**]\nverified: {'0' * 40}\n---\n")
        self.assertIn("not in this clone", self.run_tool("status")[1])
        write(self.know, "architecture.md", "---\ncovers: [gone/**]\n---\n")
        self.assertIn("gone/**", self.run_tool("status")[1])

    def test_status_without_notes_is_an_error(self):
        code, out = self.run_tool("status")
        self.assertEqual(code, 1)
        self.assertIn("knowledge init", out)

    def test_commit_warns_about_notes_that_exist_only_here(self):
        self.clone()
        self.verify()
        write(self.know, "new.md", "# New\n")
        write(self.work, "lib/tool.rb", "2\n")
        self.assertIn("1 uncommitted", commit(self.work))
        commit(self.know)
        self.assertIn("1 unpushed", self.run_tool("status")[1])
        git(self.know, "push", "-q")
        self.assertEqual(self.run_tool("status"), (0, ""))
        git(self.know, "remote", "remove", "origin")
        self.assertIn("no remote", self.run_tool("status")[1])

    # check

    def check(self):
        return self.run_tool("check", cwd=self.know)

    def test_check_passes_a_consistent_repo(self):
        self.clone()
        write(self.know, "tasks/one.md", "---\ntitle: One\nstatus: backlog\npriority: low\n---\n")
        write(self.know, "adr/0001-a.md", "---\nstatus: superseded\nsuperseded_by: 0002-b\n---\n")
        write(self.know, "adr/0002-b.md", "---\nstatus: accepted\n---\n")
        self.assertEqual(self.check(), (0, ""))

    def test_check_names_file_and_fix(self):
        self.clone()
        good = {"title": "T", "status": "backlog", "priority": "low"}
        task = lambda **f: "---\n" + "".join(f"{k}: {v}\n" for k, v in {**good, **f}.items() if v) + "---\n"
        for path, text, expected in (
            ("tasks/two.md", "# None\n", "title"),
            ("tasks/two.md", task(title=None), "title"),
            ("tasks/two.md", task(status="done"), "backlog, active"),
            ("tasks/two.md", task(priority="soon"), "high, medium, low"),
            ("tasks/two.md", task(blocked_by="[gone]"), "tasks/gone.md"),
            ("tasks/two.md", task(blocked_by="gone"), "blocked_by: [a, b]"),
            ("adr/first.md", "---\nstatus: accepted\n---\n", "0001-slug.md"),
            ("adr/0001-a.md", "# A\n", "accepted, superseded"),
            ("adr/0001-a.md", "---\nstatus: superseded\n---\n", "superseded_by"),
            ("notes.md", "---\ncovers: app/**\n---\n", "covers: [a, b]"),
            ("AGENTS.md", "x" * 6145, "6144"),
        ):
            with self.subTest(path=path, expected=expected):
                old = (self.know / path).read_text() if (self.know / path).exists() else None
                write(self.know, path, text)
                code, out = self.check()
                self.assertEqual(code, 1)
                self.assertIn(path, out)
                self.assertIn(expected, out)
                (self.know / path).unlink() if old is None else write(self.know, path, old)

    def test_check_finds_duplicate_adr_numbers(self):
        self.clone()
        for name in ("0001-a", "0001-b"):
            write(self.know, f"adr/{name}.md", "---\nstatus: accepted\n---\n")
        self.assertIn("0001", self.check()[1])

    def test_check_from_the_work_repo_checks_only_its_notes(self):
        self.clone()
        (self.work / "app/._README.md").write_bytes(b"\xa3")
        write(self.work, "tasks/theirs.md", "# Not a note\n")
        wt = self.tmp / "wt"
        git(self.work, "worktree", "add", "-q", str(wt), "-b", "wt")
        places = self.work, self.work / "app", wt, self.know / "skills"
        for cwd in places:
            with self.subTest(cwd=cwd):
                self.assertEqual(self.run_tool("check", cwd=cwd), (0, ""))
        write(self.know, "tasks/bad.md", "# None\n")
        for cwd in places:
            with self.subTest(cwd=cwd, bad=True):
                code, out = self.run_tool("check", cwd=cwd)
                self.assertEqual(code, 1)
                self.assertTrue(out.startswith("tasks/bad.md: "), out)

    def test_check_without_notes_is_an_error(self):
        for cwd, expected in ((self.work, "knowledge init"), (self.tmp, "inside a git repository")):
            with self.subTest(cwd=cwd):
                code, out = self.run_tool("check", cwd=cwd)
                self.assertEqual(code, 1)
                self.assertIn(expected, out)
                self.assertNotIn("Traceback", out)

    def test_check_works_as_the_pre_commit_hook_of_the_notes(self):
        self.clone()
        hook = self.know / ".git/hooks/pre-commit"
        write(self.know, ".git/hooks/pre-commit", f'#!/bin/sh\nexec "{sys.executable}" "{TOOL}" check\n')
        hook.chmod(0o755)
        write(self.know, "new.md", "# New\n")
        commit(self.know)
        write(self.know, "tasks/bad.md", "# None\n")
        with self.assertRaises(subprocess.CalledProcessError) as error:
            commit(self.know)
        self.assertIn("tasks/bad.md", error.exception.stderr)


if __name__ == "__main__":
    unittest.main()

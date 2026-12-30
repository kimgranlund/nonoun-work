"""Offline trial cases. All refs, files, generator stubs and commits live in a temporary repository."""
import importlib.util
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).with_name("join-prs.py").resolve()
spec = importlib.util.spec_from_file_location("join", SCRIPT)
join = importlib.util.module_from_spec(spec)
spec.loader.exec_module(join)
AGENT = "plugins/sdlc/adapters/codex/agents/sdlc-builder-l1.toml"
STUB = """
from pathlib import Path
import sys
agent = Path(%r)
if '--check' in sys.argv:
    assert agent.read_text() == 'generated'
    print('verified', __file__)
else:
    agent.write_text('generated')
"""


class Trial(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.tree = self.root / ".worktrees/trial"
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("remote", "add", "origin", str(self.root))
        self.write(AGENT, "generated")
        for host in ("codex", "claude"):
            self.write(f"plugins/sdlc/scripts/{host}_roles.py", STUB % AGENT)
        self.write("plugins/design/CHANGELOG.md", "history")
        self.write("ordinary", "base")
        self.write(".gitignore", ".worktrees/\n")
        self.base = self.record()
        self.git("worktree", "add", "--detach", "-q", "other", self.base)
        self.write("other/ordinary", "private")
        self.write("untracked", "untouched")

    def write(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)

    def git(self, *args, tree=None):
        return join.git(tree or self.root, *args)

    def record(self):
        self.git("add", "--", ".", ":(exclude)other", ":(exclude)untracked")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def head(self, n, changes, start="main"):
        self.git("switch", "--detach", "-q", start)
        for path, value in changes.items():
            self.write(path, value)
        sha = self.record()
        self.git("update-ref", f"refs/pull/{n}/head", sha)
        self.git("switch", "-q", "main")
        return f"{n}@{sha}"

    def command(self, *args, ok=True):
        result = subprocess.run([sys.executable, SCRIPT, "trial", *args], cwd=self.root,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stdout)
        return result.stdout

    def tearDown(self):
        self.assertEqual(self.git("rev-parse", "main"), self.base)
        self.assertEqual((self.root / "untracked").read_text(), "untouched")
        self.assertEqual((self.root / "other/ordinary").read_text(), "private")
        self.assertEqual(self.git("stash", "list"), "")

    def test_pin(self):
        self.head(1, {"one": "1"})
        self.assertIn("#1", self.command("1@" + self.base, ok=False))
        self.assertFalse(self.tree.exists())

    def test_stack(self):
        one = self.head(1, {"one": "1"})
        two = self.head(2, {"two": "2"}, one.split("@")[1])
        output = self.command(two, one)
        self.assertIn("#2 contains #1", output)
        self.assertIn("Joined: #" + one + " #" + two, output)
        self.assertIn("bash plugins/sdlc/scripts/check.sh && bash scripts/check-design.sh", output)
        self.assertEqual(self.git("rev-list", "--first-parent", "--count", "main..HEAD", tree=self.tree), "2")
        for ref, entry in [("HEAD^1^2", one), ("HEAD^2", two)]:
            self.assertEqual(self.git("rev-parse", ref, tree=self.tree), entry.split("@")[1])

    def test_generated(self):
        # Both heads edit one generated output.
        one = self.head(1, {AGENT: "left", "plugins/sdlc/scripts/codex_roles.py": (STUB % AGENT).replace(
            "== 'generated'", "in ('generated', 'left')"),
            "plugins/sdlc/scripts/claude_roles.py": (STUB % AGENT).replace(
            "== 'generated'", "in ('generated', 'left')")})
        two = self.head(2, {AGENT: "right"})
        out = self.command(one, two)
        self.assertEqual((self.tree / AGENT).read_text(), "generated")
        self.assertEqual(out.count("verified "), 4)
        self.assertEqual(self.git("status", "--porcelain", tree=self.tree), "")

    def test_continue(self):
        one = self.head(1, {"ordinary": "one"})
        two = self.head(2, {"ordinary": "two"})
        three = self.head(3, {"third": "three"})
        self.assertIn("ordinary", self.command(one, two, three, ok=False))
        self.assertFalse((self.tree / "third").exists())
        (self.tree / "ordinary").write_text("human")
        self.git("add", "ordinary", tree=self.tree)
        self.assertIn("Joined: #" + one + " #" + two + " #" + three, self.command("--continue"))
        self.assertEqual((self.tree / "ordinary").read_text(), "human")
        self.assertEqual((self.tree / "third").read_text(), "three")

    def test_entries(self):
        one = self.head(1, {"changelog.d/a.md": "a", "plugins/design/example": "fix"})
        two = self.head(2, {"changelog.d/b.md": "design: b"})
        out = self.command(one, two, "--move-entries")
        for name in ("a", "b"):
            self.assertIn(f"git mv -- changelog.d/{name}.md", out)
            self.assertTrue((self.tree / f"plugins/design/changelog.d/{name}.md").exists())
        self.assertEqual(self.git("status", "--porcelain", tree=self.tree), "")

    def test_refuse_ordinary(self):
        with patch.object(subprocess, "run") as run, self.assertRaisesRegex(ValueError, "ordinary"):
            join.generators(self.root, {AGENT, "ordinary"})
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()

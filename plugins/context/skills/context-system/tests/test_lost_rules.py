"""Exercise both input modes, near matches and the limits of lexical comparison."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "lost_rules.py"


class LostRules(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def compare(self, status, *args):
        result = subprocess.run([sys.executable, "-B", SCRIPT, *args], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr + result.stdout)
        return result.stdout

    def test_moves_and_losses(self):
        (self.root / "old").write_text("Background.\n\nYou must check the invoice before sending it.\n"
                                      "Never publish drafts. Keep 12 copies. If blocked, ask for help.")
        (self.root / "new").write_text("You must check the final invoice before sending it. Keep 2 copies.")
        (self.root / "other").write_text("# Restrictions\nNever publish drafts.")
        report = self.compare(1, "old", "new", "--also", "other")
        self.assertIn("kept old:4 -> other:2", report)
        self.assertIn("hint old:4 Keep 12 copies", report)
        self.assertIn("hint old:4 If blocked", report)
        self.assertIn("2 hints", report)
        self.assertIn("Read each", report)

    def test_bare_markers(self):
        (self.root / "old").write_text("1.\n2.\n3)\n4.")
        (self.root / "new").write_text("")
        self.assertIn("0 hints", self.compare(0, "old", "new"))

    def test_unmarked_rule_and_number(self):
        (self.root / "old").write_text("Unknown facts are qualified, removed or verified. "
                                      "Keep the last 12 copies of the invoice in the original format.")
        (self.root / "new").write_text("Keep the last 13 copies of the invoice in the original format.")
        report = self.compare(1, "old", "new")
        self.assertIn("old:1 Unknown facts", report)
        self.assertIn("old:1 Keep the last 12", report)
        self.compare(2, "old")
        self.compare(2, "old", "new", "--base", "HEAD")

    def test_base(self):
        def git(*args):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

        git("init")
        guide = self.root / "guide"
        guide.mkdir()
        path = guide / "rules.md"
        path.write_text("You must not publish this guide before the team signs off.")
        git("add", "guide")
        git("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-m", "source")
        self.compare(0, "guide/rules.md", "--base", "HEAD")
        path.write_text("You must publish this guide before the team signs off.")
        self.assertIn("hint guide/rules.md:1", self.compare(1, "guide/rules.md", "--base", "HEAD"))
        self.compare(2, "guide/rules.md", "--base", "missing")
        self.compare(2, "guide/rules.md", "absent")

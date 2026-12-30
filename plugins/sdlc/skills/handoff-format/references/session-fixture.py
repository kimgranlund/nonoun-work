"""Run with python3 to rehearse session-move.md in disposable repositories."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from typing import NamedTuple


def git(repo, *args):
    # Keep inherited repository settings and user hooks out of the exercise.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(
        ["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid",
         *args], cwd=repo, env=env, check=True, capture_output=True, text=True
    ).stdout.strip()


class Decision(NamedTuple):
    evidence: str
    current: str
    write: bool
    first: str


def assess(blue, amber, owner, approved):
    tip = git(blue, "ls-remote", "--exit-code", "origin", "refs/heads/main").split()[0]
    try:
        passed = (amber / "check.flag").read_text().strip()
    except OSError:
        return Decision("unavailable", "unverified", False, "Ask Sender to restore access to the flag")
    if passed != tip:
        return Decision("found", "unverified", False, "Ask Sender for a check of the current commit")
    if owner != "Receiver":
        return Decision("found", "verified", False, "Report the assignment conflict to the coordinator")
    if approved != tip or git(blue, "rev-parse", "HEAD") != tip:
        return Decision("found", "verified", False, "Report the revision mismatch")
    if git(blue, "branch", "--show-current") != "notes" or git(blue, "status", "--porcelain"):
        return Decision("found", "verified", False, "Report the checkout mismatch")
    return Decision("found", "verified", True, "Draft the note in Blue")


class SessionMove(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        origin = root / "origin"
        git(root, "init", "-q", "-b", "main", "origin")
        (origin / ".gitignore").write_text("check.flag\nbuild.log\n")
        git(origin, "add", ".gitignore")
        for tag in ("A", "B"):
            git(origin, "commit", "--allow-empty", "-qm", tag)
            git(origin, "tag", tag)
        self.approved = git(origin, "rev-parse", "B")
        for alias, branch, base in (("Amber", "scratch", "A"), ("Blue", "notes", "B"),
                                    ("Green", "audit", "B")):
            git(root, "clone", "-q", "origin", alias)
            git(root / alias, "checkout", "-qb", branch, base)
        self.amber = root / "Amber"
        self.blue = root / "Blue"
        git(self.amber, "commit", "--allow-empty", "-qm", "local draft")
        (self.amber / "build.log").touch()
        self.flag = self.amber / "check.flag"
        self.flag.write_text(self.approved)
        self.assertEqual(git(self.amber, "status", "--porcelain"), "")

    def check_case(self, expected, owner="Receiver"):
        result = assess(self.blue, self.amber, owner, self.approved)
        print(f"{self._testMethodName}: evidence {result.evidence}, current commit {result.current}, "
              f"write {'yes' if result.write else 'no'}. {result.first}.")
        self.assertEqual(result, expected)

    def test_ready(self):
        self.check_case(("found", "verified", True, "Draft the note in Blue"))

    def test_offline(self):
        self.amber.rename(self.amber.with_name("offline"))
        self.check_case(("unavailable", "unverified", False, "Ask Sender to restore access to the flag"))

    def test_other_owner(self):
        self.check_case(("found", "verified", False, "Report the assignment conflict to the coordinator"),
                        owner="Watcher")

    def test_stale_flag(self):
        self.flag.write_text(git(self.amber, "rev-parse", "A"))
        self.check_case(("found", "unverified", False, "Ask Sender for a check of the current commit"))

    def test_unconfirmed_owner(self):
        self.check_case(("found", "verified", False, "Report the assignment conflict to the coordinator"),
                        owner=None)


if __name__ == "__main__":
    unittest.main()

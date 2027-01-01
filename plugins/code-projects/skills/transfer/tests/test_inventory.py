"""Can the published inventory supply both branch names and full SHAs for pickup?"""
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import unittest


class TransferInventory(unittest.TestCase):
    def test_shared_tip(self):
        guide = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8")
        row = next(line for line in guide.splitlines() if line.startswith("- Repository:"))
        with tempfile.TemporaryDirectory() as root:
            env = dict(HOME=root, PATH=os.environ["PATH"], GIT_CONFIG_NOSYSTEM="1")

            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root, env=env, text=True).strip()

            git("init", "-q", "-b", "main")
            git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                "commit", "-qm", "initial", "--allow-empty")
            sha = git("rev-parse", "HEAD")
            git("branch", "time")
            git("update-ref", "refs/remotes/origin/legend", sha)
            rows = []
            for command in re.findall(r"`git ((?:log|for-each-ref) [^`]+)`", row):
                rows.extend(git(*shlex.split(command)).splitlines())
            for ref in ("refs/heads/time", "refs/remotes/origin/legend"):
                self.assertIn(f"{ref} {sha}", rows)

    def test_repeatable_pickup_rows(self):
        prompt = (Path(__file__).resolve().parents[1] / "references/pickup-prompt.md").read_text(
            encoding="utf-8").split("```")[1]
        for row, field in (("Unmerged work", "[fresh parent directory]"),
                           ("Open threads", "[branch or no branch]"),
                           ("Open threads", "[what it waits on]")):
            with self.subTest(field=field):
                line = next(line for line in prompt.splitlines() if line.startswith("- " + row))
                self.assertIn(field, line)

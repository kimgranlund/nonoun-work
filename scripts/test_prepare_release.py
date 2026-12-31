"""Run with python3 scripts/test_prepare_release.py from the repository root."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path("plugins/sdlc/scripts").resolve()))
import digest

script = Path(__file__).with_name("prepare-release.py")
spec = importlib.util.spec_from_file_location("release", script)
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class Preparation(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = copy.deepcopy(release.EXAMPLE)

    def test_fields(self):
        example = json.loads(subprocess.check_output([sys.executable, script, "--example"]))
        release.validate(example)
        for key in example:
            with self.assertRaisesRegex(ValueError, key):
                release.validate({k: v for k, v in example.items() if k != key})
        with self.assertRaisesRegex(ValueError, "surprise"):
            release.validate(dict(example, surprise=1))

    def test_versions(self):
        for host in ("claude", "codex"):
            file = self.root / f"plugins/sdlc/.{host}-plugin/plugin.json"
            file.parent.mkdir(parents=True)
            file.write_text('{"version":"1.27.0"}')
        for versions, problem in [({}, "sdlc"), ({"sdlc": "1.27.0"}, "higher"),
                                  ({"sdlc": "1.28.0", "design": "1.0.0"}, "design")]:
            with patch.object(release, "git", side_effect=["", "v1.0.97", "plugins/sdlc/a\0"]), \
                    self.assertRaisesRegex(ValueError, problem):
                release.plan(self.root, dict(self.data, versions=versions), "main")
        self.assertEqual(file.read_text(), '{"version":"1.27.0"}')

    def test_settings(self):
        for host in ("claude", "codex"):
            file = self.root / f"plugins/sdlc/.{host}-plugin/plugin.json"
            file.parent.mkdir(parents=True)
            file.write_text('{"version":"1.27.0"}')
        # The released parser knows more keys than its repository used.
        previous = "KEYS = {'write_areas': SWITCH, **{'report.' + k: NUMBER for k in ('retries',)}}"

        def plan(settings, minimum):
            agents = f"# Rules\n<!-- sdlc:settings:start -->\n{settings}\n<!-- sdlc:settings:end -->\n"
            with patch.object(release, "settings_at", return_value=(agents, minimum)), \
                    patch.object(release, "git", side_effect=["", "v1.0.97", "plugins/sdlc/a\0", previous]) as git:
                result = release.plan(self.root, self.data, "main")
                git.assert_called_with(self.root, "show", "v1.0.97:plugins/sdlc/scripts/roots.py")
                return result[0]

        old = "write_areas: on\n# gate_prompts: ignored\nreport.retries: 3"
        new = old + "\ngate_prompts: scripts/prompts.json"
        self.assertEqual(plan(old, "plugin_min: 1.9.0"), "1.0.97")
        for minimum in ("", "plugin_min: 1.9.0", "plugin_min: 1.x"):
            with self.assertRaisesRegex(ValueError, "gate_prompts.*plugin_min: 1[.]28[.]0"):
                plan(new, minimum)
        self.assertEqual(plan(new, "plugin_min: 1.28.0"), "1.0.97")
        self.assertEqual(plan(new + "\nplugin_min: 1.29", "plugin_min: 1.27"), "1.0.97")

    def test_report(self):
        folder = self.root / "docs/reports"
        folder.mkdir(parents=True)
        (folder / "previous-release-1-0-97.md").touch()
        (self.root / "docs/README.md").write_text("- [Release 1.0.97](reports/previous-release-1-0-97.md)")
        self.data["contents"][0][2] = "open | closed"
        file = release.report(self.root, self.data, "1.0.97", "Marketplace release: `sdlc` 1.28.0.")
        text = (self.root / file).read_text()
        self.assertEqual(digest.table(text, "Contents")[0]["Change"], "open | closed")
        rows = digest.table(text, "Verification")
        self.assertEqual(len(rows), 8)
        self.assertEqual({row["Result"] for row in rows}, {"PENDING"})
        self.assertIn("Linux before the tag", [row["Check"] for row in rows])
        self.assertIn("design browser suite (local)", [row["Check"] for row in rows])
        with self.assertRaisesRegex(ValueError, "exists"):
            release.report(self.root, self.data, "1.0.97", "")
        self.assertEqual((self.root / file).read_text(), text)

    def test_rollback(self):
        scratch = self.root / "scratch"
        scratch.mkdir()
        for name in ("deleted", "changed", "last"):
            (self.root / name).write_text("original")
        for name in ("added", "changed", "last"):
            (scratch / name).write_text("replacement")
        replace = os.replace

        def interrupt(source, target):
            if source == scratch / "last":
                raise OSError("interrupted")
            replace(source, target)

        with patch.object(os, "replace", interrupt), self.assertRaisesRegex(OSError, "interrupted"):
            release.install(self.root, scratch, ["changed", "added", "deleted", "last"])
        self.assertFalse((self.root / "added").exists())
        for name in ("deleted", "changed", "last"):
            self.assertEqual((self.root / name).read_text(), "original")


class MainSettings(unittest.TestCase):
    def git(self, *args):
        return release.git(self.root, *args)

    def commit(self):
        self.git("add", "-A")
        self.git("-c", "user.name=test", "-c", "user.email=test@example.org",
                 "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name) / "repo"
        self.root.mkdir()
        self.data = self.root.parent / "data.json"
        self.data.write_text(json.dumps(release.EXAMPLE))
        self.git("init", "-q", "-b", "main")
        for host in ("claude", "codex"):
            file = self.root / f"plugins/sdlc/.{host}-plugin/plugin.json"
            file.parent.mkdir(parents=True)
            file.write_text('{"version":"1.27.0"}')
        keys = self.root / "plugins/sdlc/scripts/roots.py"
        keys.parent.mkdir()
        keys.write_text("KEYS = {}")
        self.commit()
        self.git("tag", "v1.0.97")
        keys.write_text("KEYS = {'write_areas': SWITCH}")
        (self.root / "AGENTS.md").write_text(
            "<!-- sdlc:settings:start -->\nwrite_areas: on\n<!-- sdlc:settings:end -->\n")
        self.config = self.root / ".sdlc/config"
        self.config.parent.mkdir()
        (self.root / ".gitignore").write_text(".sdlc/\n")
        self.base = self.commit()

    def raise_minimum(self):
        self.config.write_text("plugin_min: 1.28.0\n")
        self.git("add", "-f", ".sdlc/config")
        return self.commit()

    def call(self, *args, error=None):
        before = self.git("rev-parse", "HEAD")
        result = subprocess.run([sys.executable, script.resolve(), *args, self.data], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, int(bool(error)), result.stderr)
        if error:
            self.assertRegex(result.stderr, error)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.assertEqual(self.git("status", "--porcelain"), "")
        return result.stdout

    def compare(self, tested, tip, *errors):
        self.git("update-ref", "refs/remotes/origin/main", tip)
        result = subprocess.run([sys.executable, script.resolve(), "--same-as", tested], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, int(bool(errors)), result.stderr)
        for needle in errors or (tested, tip):
            self.assertIn(needle, result.stderr if errors else result.stdout)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_file_and_close(self):
        self.compare(self.base, self.base)
        work = self.root / "docs/work"
        ticket = work / "0123-example"
        ticket.mkdir(parents=True)
        (ticket / "handoff.md").write_text("open")
        (work / "ROADMAP.md").write_text("one")
        self.commit()
        (ticket / "handoff.md").write_text("done")
        ticket.rename(work / ".0123-example")
        (work / "ROADMAP.md").write_text("none")
        (work / "NOTES.md").write_text("follow-up")
        tip = self.commit()
        self.git("checkout", "-qb", "release", self.base)
        (self.root / "CHANGELOG.md").write_text("release")
        self.commit()
        self.compare(self.base, tip)

    def test_release_exceptions_do_not_apply(self):
        paths = ["CHANGELOG.md", "docs/reports/release.md", "changelog.d/new.md", "scripts/test.py",
                 "docs/references/release.md", "docs/work/0123-example/guide.md", "AGENTS.md"]
        for path in paths:
            file = self.root / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("changed")
        self.compare(self.base, self.commit(), *paths)

    def test_check_inputs(self):
        paths = ["docs/work/evals/0000-baseline.md", "docs/work/evals/table-lock.json",
                 "docs/work/0123-example/skips.md", "docs/work/.0123-example/verifier-L2.md"]
        for path in paths:
            file = self.root / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("changed")
        self.compare(self.base, self.commit(), *paths)

    def test_mode(self):
        path = "docs/work/ROADMAP.md"
        file = self.root / path
        file.parent.mkdir(parents=True)
        file.write_text("one")
        tested = self.commit()
        self.git("config", "core.filemode", "true")
        file.chmod(0o755)
        self.compare(tested, self.commit(), path)

    def test_link(self):
        path = "docs/work/NOTES.md"
        file = self.root / path
        file.parent.mkdir(parents=True)
        file.symlink_to("../../AGENTS.md")
        self.compare(self.base, self.commit(), path)

    def test_unrelated_commit(self):
        path = "docs/work/NOTES.md"
        file = self.root / path
        file.parent.mkdir(parents=True)
        file.write_text("side")
        tested = self.commit()
        self.git("checkout", "-qb", "other", self.base)
        file.parent.mkdir(parents=True)
        file.write_text("main")
        self.compare(tested, self.commit(), "not an ancestor", path)

    def test_merge_discards_tested_change(self):
        file = self.root / "test.py"
        file.write_text("one")
        common = self.commit()
        file.write_text("two")
        tested = self.commit()
        self.git("checkout", "-qb", "records", common)
        notes = self.root / "docs/work/NOTES.md"
        notes.parent.mkdir(parents=True)
        notes.write_text("new")
        self.commit()
        self.git("merge", "-q", "--no-commit", "-s", "ours", tested)
        self.compare(tested, self.commit(), "test.py")

    def test_change_then_undo(self):
        file = self.root / "script.py"
        file.write_text("pass")
        self.commit()
        file.unlink()
        self.compare(self.base, self.commit(), "script.py")

    def test_check_committed_settings_only(self):
        self.config.write_text("plugin_min: 1.28.0\n")
        self.call("--check-settings", error=r"write_areas.*plugin_min: 1\.28\.0 in .sdlc/config on main.*Linux")
        head = self.raise_minimum()
        self.assertIn(head, self.call("--check-settings"))

    def test_release_only_raise(self):
        self.git("checkout", "-qb", "release")
        self.raise_minimum()
        self.call(error=r"plugin_min: 1\.28\.0 in .sdlc/config on main.*Linux")

    def test_remote_main_first(self):
        self.git("update-ref", "refs/remotes/origin/main", self.base)
        self.raise_minimum()
        self.call("--check-settings", error=r"plugin_min: 1\.28\.0 in .sdlc/config on main")

    def test_linux_diff(self):
        head = self.raise_minimum()
        self.git("checkout", "-qb", "release")
        report = self.root / "docs/reports/release.md"
        report.parent.mkdir(parents=True)
        report.write_text("draft")
        self.commit()
        self.assertIn(head, self.call("--check-settings"))
        with patch.object(release, "prepare") as prepare:
            release.main(self.root, release.EXAMPLE)
            prepare.assert_called_once()
        self.config.write_text("plugin_min: 1.29.0\n")
        self.commit()
        self.call("--check-settings", error=r"Linux checks main.*\.sdlc/config")
        self.call(error=r"Linux checks main.*\.sdlc/config")


if __name__ == "__main__":
    unittest.main()

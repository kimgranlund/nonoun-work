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
                release.plan(self.root, dict(self.data, versions=versions))
        self.assertEqual(file.read_text(), '{"version":"1.27.0"}')

    def test_settings(self):
        for host in ("claude", "codex"):
            file = self.root / f"plugins/sdlc/.{host}-plugin/plugin.json"
            file.parent.mkdir(parents=True)
            file.write_text('{"version":"1.27.0"}')
        config = self.root / ".sdlc/config"
        config.parent.mkdir()
        # The released parser knows more keys than its repository used.
        previous = "KEYS = {'write_areas': SWITCH, **{'report.' + k: NUMBER for k in ('retries',)}}"

        def plan(settings, minimum):
            (self.root / "AGENTS.md").write_text(
                f"# Rules\n<!-- sdlc:settings:start -->\n{settings}\n<!-- sdlc:settings:end -->\n")
            config.write_text(minimum)
            with patch.object(release, "git", side_effect=["", "v1.0.97", "plugins/sdlc/a\0", previous]) as git:
                result = release.plan(self.root, self.data)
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


if __name__ == "__main__":
    unittest.main()

"""Run the guide's offline example in a standalone copy, including its hook."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


def bash_block(path):
    blocks = re.findall(r"```bash\n(.*?)```", path.read_text(encoding="utf-8"), re.S)
    if len(blocks) != 1:
        raise AssertionError(f"Expected one Bash example in {path.name}")
    return blocks[0]


class Example(unittest.TestCase):
    def test_example(self):
        with tempfile.TemporaryDirectory(prefix="plugin trial ") as tmp:
            guide = Path(tmp) / "guide"
            source = Path(__file__).resolve().parents[1]
            # TMPDIR can itself be inside the skill.
            for name in ("SKILL.md", "references/architecture.md", "scripts/validate_cross_harness.py"):
                target = guide / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source / name, target)
            build = bash_block(guide / "references/architecture.md")
            validate = bash_block(guide / "SKILL.md")
            output = subprocess.check_output(
                ["bash", "-ec", build + validate], cwd=guide, text=True,
                env=dict(os.environ, TMPDIR=tmp))
            self.assertEqual(output.splitlines()[0], "pong")
            self.assertIn("CLEAN", output)
            # macOS mktemp ignores TMPDIR, so take the folder from the example's own output.
            root = Path(output.splitlines()[1])
            self.assertEqual(root.name, "local-demo")
            # GNU mktemp uses TMPDIR, so TemporaryDirectory owns that case.
            if not root.parent.parent.samefile(tmp):
                self.addCleanup(root.parent.rmdir)
                self.addCleanup(shutil.rmtree, root)
            for host in ("claude", "codex"):
                manifest = json.loads((root / f".{host}-plugin/plugin.json").read_text())
                self.assertEqual(manifest["skills"], "./skills/")
                self.assertNotIn("hooks", manifest)
            skill = root / "skills/local-ping/SKILL.md"
            self.assertIn("](scripts/ping.sh)", skill.read_text())
            config = json.loads((root / "hooks/hooks.json").read_text())
            entry, = config["hooks"]["SessionStart"]
            self.assertNotIn("matcher", entry)
            action, = entry["hooks"]
            self.assertEqual(action["type"], "command")
            for args in (["sh", skill.parent / "scripts/ping.sh"], ["sh", "-c", action["command"]]):
                result = subprocess.check_output(args, cwd=tmp, input="{}", text=True,
                                                 env=dict(os.environ, CLAUDE_PLUGIN_ROOT=str(root)))
                self.assertEqual(result, "pong\n")


if __name__ == "__main__":
    unittest.main()

"""Check the command and the single open decision in the shipped instructions."""
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
TEXT = (SKILL / "SKILL.md").read_text(encoding="utf-8")


class Grill(unittest.TestCase):
    def test_one_open_fork(self):
        method = TEXT.split("## Method")[1].split("## Write it down")[0]
        self.assertIn("one question", method)
        for source in (method, (SKILL / "references/best-practices.md").read_text(encoding="utf-8")):
            self.assertNotRegex(source, r"Round 1 =|Never drip single|Never trickle one")

    def test_records_command(self):
        command, = re.findall(r"`(python3 [^`]+ records-dir [^`]+)`", TEXT)
        prefix, task = command.split(" records-dir ")
        self.assertIn("Bash(" + prefix + ":*)", TEXT.split("---")[1])
        self.assertEqual(task, "<task-dir>")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / ".sdlc/holds").mkdir(parents=True)
            args = [s.replace("${CLAUDE_PLUGIN_ROOT}", str(SKILL.parents[1]))
                    for s in shlex.split(command.replace(task, ".sdlc/holds"))]
            result = subprocess.check_output(args, cwd=root, text=True)
            self.assertEqual(Path(result.strip()), root / ".sdlc/runtime/tasks/holds")


if __name__ == "__main__":
    unittest.main()

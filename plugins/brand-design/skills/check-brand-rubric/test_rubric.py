"""Check the standalone positioning route, scorecard and lint invocation."""
from pathlib import Path
import re
import shlex
import unittest


ROOT = Path(__file__).resolve().parent
GUIDE = (ROOT / "SKILL.md").read_text(encoding="utf-8")
SHORT = (ROOT / "references/short-rubrics.md").read_text(encoding="utf-8")


class Rubric(unittest.TestCase):
    def test_positioning_route(self):
        procedure = GUIDE.split("## Procedure")[1].split("passage diagnostic")[0]
        self.assertRegex(procedure.lower(), r"positioning.{0,60}brand strategy.{0,40}one paragraph")

    def test_strategy_card(self):
        table = SHORT.split("## Brand strategy")[1].split("## Visual identity")[0]
        rows = [line.split("|")[1].strip() for line in table.splitlines() if line.startswith("| ")][1:]
        self.assertEqual(len(rows), 6)
        self.assertEqual([row for row in rows if "(d)" in row], ["Cultural root (d)", "Point of view (d)"])

    def test_lint_arguments(self):
        command, = re.findall(r"`(python3\s+[^`]*brand_lint[^`]*)`", GUIDE)
        self.assertEqual(shlex.split(command.replace("${CLAUDE_PLUGIN_ROOT}", "/my plugin")
                                 .replace("$artifact", "/my draft.md")),
                         ["python3", "/my plugin/scripts/brand_lint.py", "/my draft.md"])


if __name__ == "__main__":
    unittest.main()

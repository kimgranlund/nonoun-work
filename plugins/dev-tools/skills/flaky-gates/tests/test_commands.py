"""Check the commands a reader gets with just this skill, without invoking the test recursively."""
from pathlib import Path
import shlex
import unittest


class DocumentedCommands(unittest.TestCase):
    def test_commands_resolve_from_skill_folder(self):
        root = Path(__file__).resolve().parents[1]
        guide = root / "references" / "diagnose-before-blaming-load.md"
        block = guide.read_text().split("```sh\n")[1].split("```")[0]
        scripts = []
        for line in block.splitlines():
            python, flag, path = shlex.split(line, comments=True)
            self.assertEqual((python, flag), ("python3", "-B"))
            self.assertTrue((root / path).is_file(), path)
            scripts.append(path)
        self.assertCountEqual(scripts, ["scripts/stale_order.py", "scripts/same_pattern.py",
                                        "scripts/test_fixtures.py"])


if __name__ == "__main__":
    unittest.main()

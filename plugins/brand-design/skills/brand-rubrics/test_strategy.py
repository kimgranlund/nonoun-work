"""Follow the positioning entry to the full scorecard."""
from pathlib import Path
import re
import unittest


class Strategy(unittest.TestCase):
    def test_strategy(self):
        root = Path(__file__).resolve().parent
        guide = (root / "SKILL.md").read_text(encoding="utf-8")
        entry = re.search(r"^\|.*positioning.*\| `([^`]+)` \|$", guide, re.M | re.I)
        self.assertIsNotNone(entry)
        card = (root / entry[1]).read_text(encoding="utf-8")
        dimensions = re.findall(r"^## (D\d+) (.*)$", card, re.M)
        self.assertEqual([key for key, _ in dimensions], ["D1", "D2", "D3", "D4", "D5", "D6"])
        self.assertEqual([key for key, name in dimensions if "(directional)" in name], ["D1", "D3"])
        for section in re.split(r"^## D\d+ ", card, flags=re.M)[1:]:
            anchors, test = section.split("**Hard test:**")
            for score in (1, 3, 5):
                self.assertIn(f"**{score}**", anchors)
            self.assertRegex(test.splitlines()[0], r"cap .*?2\b")


if __name__ == "__main__":
    unittest.main()

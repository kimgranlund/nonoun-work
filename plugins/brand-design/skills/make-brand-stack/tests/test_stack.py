"""Check the sheet a reader copies, including gaps and conflicting sources."""
from pathlib import Path
import re
import unittest


class Stack(unittest.TestCase):
    def setUp(self):
        here = Path(__file__).resolve().parents[1]
        guide = (here / "SKILL.md").read_text()
        self.example, = re.findall(r"^```\n(.*?)^```$", guide, re.M | re.S)
        self.template = (here / "references/brand-stack-one-pager.md").read_text()

    def test_sheet(self):
        tiers = re.split(r"^## ", self.template, flags=re.M)[1:]
        self.assertEqual(len(tiers), 6)
        for tier, key in zip(tiers, ("ROOT", "POSITION", "POV", "EXPRESSION", "PRODUCT", "STEWARDSHIP")):
            self.assertEqual(re.findall(r"{{(\w+)}}", tier),
                             [key + suffix for suffix in ("_THESIS", "_ELABORATION", "_SOURCES")])
            # A single Markdown newline collapses into the preceding paragraph.
            self.assertIn("\n\n*Sources: {{" + key + "_SOURCES}}*", tier)

    def test_example(self):
        tiers = dict(re.findall(r"^## (\d) .*?\n(.*?)(?=^## |\Z)", self.example, re.M | re.S))
        self.assertRegex(tiers["5"].strip(), r"^\W*not yet defined \(layer 06 missing\)$")
        for number, layers in [("1", ["01"]), ("4", ["01", "05"])]:
            body, separator, sources = tiers[number].strip().partition("\n\n*Sources: ")
            self.assertTrue(separator, f"tier {number} needs a separate Sources paragraph")
            self.assertLessEqual(len(body.split("\n", 1)[1].split()), 50)
            self.assertCountEqual(re.findall(r"(\d\d)-[\w/-]+\.md § [^·*\n]+", sources), layers)
        self.assertIn("03", tiers["4"])
        self.assertIn("04", tiers["4"])
        self.assertIn("Conflict", tiers["4"])


if __name__ == "__main__":
    unittest.main()

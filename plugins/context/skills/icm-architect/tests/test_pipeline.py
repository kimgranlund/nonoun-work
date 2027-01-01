"""Follow the pipeline starters as shipped, without a host or a peer skill."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Pipeline(unittest.TestCase):
    def test_route_from_entry_to_each_stage(self):
        templates = ROOT / "assets/templates"
        entry = (templates / "CLAUDE.md").read_text(encoding="utf-8")
        pipeline = (templates / "CONTEXT.md").read_text(encoding="utf-8")
        self.assertRegex(entry, r"(?m)^\| [^|]+ \| `CONTEXT.md` \|")
        stages = re.findall(r"(?m)^\| `(\d\d_[^/|`]+)", pipeline)
        self.assertTrue(stages)
        for stage in stages:
            self.assertIn(f"`stages/{stage}/CONTEXT.md`", pipeline)

    def test_gate_order(self):
        guide = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        steps = guide.split("## Restructure mode")[1].split("## The walk test")[0]
        before, _ = steps.split("Get approval.")
        self.assertIn("case-folded", before)

    def test_link_check_order(self):
        checks = (ROOT / "references/reference-integrity.md").read_text(encoding="utf-8")
        sequence = checks.split("## Copy, verify, then remove")[1].split("## Durability")[0]
        self.assertIn("relative links", sequence)
        self.assertLess(sequence.index("content hash"), sequence.index("relative links"))
        self.assertLess(sequence.index("relative links"), sequence.index("Remove the original"))

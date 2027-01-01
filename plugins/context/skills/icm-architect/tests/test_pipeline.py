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

    def test_two_runs_keep_separate_handoffs(self):
        for source in ("references/core.md", "assets/templates/stage-CONTEXT.md"):
            with self.subTest(source=source):
                contract = (ROOT / source).read_text(encoding="utf-8")
                working = re.search(r"(?m)^- Working[^:]*: (\S+)", contract)[1]
                output = re.search(r"## Outputs\n- (\S+)", contract)[1]
                for run in ("r1", "r2"):
                    path = f"output/{run}.md"
                    self.assertTrue(working.replace("{id}", run).endswith("/" + path))
                    self.assertEqual(output.replace("{id}", run), path)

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

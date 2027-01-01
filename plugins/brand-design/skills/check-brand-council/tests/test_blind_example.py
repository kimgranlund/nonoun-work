"""Both seats must count when the dispatcher uses the documented reply format."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


class BlindExample(unittest.TestCase):
    def test_two_reports(self):
        skill = Path(__file__).resolve().parents[1]
        guide = (skill / "references/council-check.md").read_text(encoding="utf-8")
        self.assertIn("## Blind reply example", guide)
        example = guide.split("## Blind reply example", 1)[1].split("```text\n", 1)[1].split("```", 1)[0]
        seats = {
            handle: dict(role=role, panel="label", report=example.replace("crumb-c", handle))
            for handle, role in (("crumb-c", "lead"), ("crust-k", "member"))
        }
        run = subprocess.run(
            [sys.executable, "-I", str(skill.parents[1] / "scripts/council_check.py"), "outcomes"],
            input=json.dumps(dict(label="Loaf", participants=seats)), text=True,
            stdout=subprocess.PIPE, check=True,
        )
        result = json.loads(run.stdout)
        self.assertEqual(result["outcomes"], {key: "findings" for key in seats})
        self.assertTrue(result["meets_minimum"])


if __name__ == "__main__":
    unittest.main()

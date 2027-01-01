"""Check the standalone solving recipe against the round and closing CLI contracts."""
import re
import unittest
from pathlib import Path


GUIDE = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text()


class SolveGuide(unittest.TestCase):
    def test_round_commands(self):
        calls = [line.split()[2:] for line in GUIDE.splitlines()
                 if line.startswith("python3 ../../scripts/conductor.py ")]
        for number in ("<r>", "closing"):
            steps = ("packet", "ingest") if number == "closing" else ("packet", "ingest", "relay", "verdict", "route")
            for step in steps:
                with self.subTest(step=step, number=number):
                    args = [step, "--run", "<run-dir>", "--phase", "solving", "--round", number]
                    if step in ("packet", "ingest"):
                        args.extend(["--recipient", "<pid>"])
                    if step == "ingest":
                        args.extend(["--return", "<return-file>"])
                    self.assertIn(args, calls)

    def test_result_sources(self):
        # Minimal CLI responses from a finished, budget-limited run.
        replies = {"route": {"status": "budget_exhausted"},
                   "closing": {"report": "docs/council/sample.md", "status": "DONE",
                               "findings": {"minority_report_present": False}}}
        fields = re.findall(r"`((?:closing|route)\.[\w.]+)`", GUIDE.split("## Closing")[-1])
        values = []
        for field in fields:
            value = replies
            for key in field.split("."):
                value = value[key]
            values.append(value)
        self.assertEqual(values[:3], ["docs/council/sample.md", "budget_exhausted", False])

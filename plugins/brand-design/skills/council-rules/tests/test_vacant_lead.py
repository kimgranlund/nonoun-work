"""Run the guide's two conflicting replies through the council checker."""
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest


class VacantLead(unittest.TestCase):
    def test_hung(self):
        skill = Path(__file__).resolve().parents[1]
        guide = (skill / "references/severity-and-voting.md").read_text(encoding="utf-8")
        case = guide.partition("### Vacant lead\n")[2].partition("\n### ")[0]
        self.assertIn("- leads: label=VACANT", case)
        rows = case.split("```\n", 1)[1].split("\n\n", 1)[0].splitlines()[2:]
        members = [tuple(field.strip() for field in row.split("|")[1:5]) for row in rows]
        self.assertEqual(members, [("crumb-c", "label", "member", "active"),
                                   ("crust-k", "label", "member", "active")])
        reports = re.findall(r"```text\n(Critic: .*?)```", case, re.S)
        self.assertEqual(len(reports), 2)
        seats = {}
        for (handle, panel, role, _), report, tier in zip(members, reports, ("Critical", "Major")):
            self.assertIn(f'| "Nut free" and "walnuts" | {tier} |', report)
            seats[handle] = dict(panel=panel, role=role, report=report)
        checker = skill.parents[1] / "scripts/council_check.py"
        packet = dict(label="Loaf", participants=seats, contested=list(seats))
        result = subprocess.run([sys.executable, "-I", str(checker), "outcomes"],
                                input=json.dumps(packet), text=True, stdout=subprocess.PIPE, check=True)
        counts = json.loads(result.stdout)
        self.assertCountEqual(counts["counted"], seats)
        self.assertTrue(counts["meets_minimum"])
        self.assertEqual(counts["third_voters"], [])


if __name__ == "__main__":
    unittest.main()

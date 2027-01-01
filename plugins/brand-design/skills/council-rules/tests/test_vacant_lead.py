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
            lines = report.splitlines()
            self.assertEqual(lines[:3], [f"Critic: {handle} · Artifact: Loaf",
                                         "| # | Finding | Evidence | Severity |", "|---|---|---|---|"])
            self.assertEqual(len(lines), 5)
            self.assertRegex(lines[4], r"^Verdict: \S")
            self.assertIn(f'| "Nut free" and "walnuts" | {tier} |', lines[3])
            seats[handle] = dict(panel=panel, role=role, report=report)
        self.assertIn("severity **hung**", case)
        # The paper exercise works alone. In a plugin also require the actual vote check.
        if skill.parent.name != "skills":
            return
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

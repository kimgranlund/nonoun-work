"""Exercise the participant example against its two-claim Field."""
import json
from pathlib import Path
import re
import unittest

GUIDE = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text()


class PositionExample(unittest.TestCase):
    def test_debate(self):
        examples = re.findall(r"```json\n(.*?)\n```", GUIDE, re.S)
        self.assertTrue(examples, "missing complete JSON Position")
        position = json.loads(examples[0])
        field = {"round": 0, "claims": ["C-1", "C-2"], "verification_assignment": "C-2"}
        self.assertEqual(position["round"], field["round"] + 1)
        self.assertNotIn("round0_contract", position)
        self.assertEqual(set(position["agreement_vector"]), set(field["claims"]))
        self.assertIn(field["verification_assignment"], [v["target"] for v in position["verifications"]])
        change, = position["concessions"]
        self.assertEqual((change["prior_claim"], change["replaced_by"]), tuple(field["claims"]))
        self.assertTrue(change["because"])
        self.assertTrue(change["evidence"])

    def test_closing_covers_both_outcomes(self):
        closing = GUIDE.partition("## Closing")[2].split("\n## ")[0]
        for name in ("initial_thesis", "final_thesis", "why_final_superior", "residual_risks_accepted",
                     "concessions", "prior_claim", "changed_by", "because", "survivals", "claim",
                     "tested_by", "why_it_held"):
            self.assertIn(f"`{name}`", closing)

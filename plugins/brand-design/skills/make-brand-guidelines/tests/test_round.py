"""Replay the worked handoff from the two documents a standalone reader gets."""
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")
GUIDE = (ROOT / "references/guided-round.md").read_text(encoding="utf-8")


class GuidedRound(unittest.TestCase):
    def test_decline(self):
        pick = " ".join(GUIDE.split("## The pick")[1].split("## Record")[0].split())
        self.assertIn("append neither a choice nor a deferral", pick)
        self.assertIn("open", pick)
        self.assertIn("no pick", SKILL)

    def test_handoff(self):
        example = GUIDE.partition("## Bakery handoff")[2].split("\n## ")[0]
        rows = [line.strip("|").split("|") for line in example.splitlines()
                if line.startswith("|")]
        self.assertEqual(len(rows), 5)  # header, separator, three actual choices
        fields = [s.strip() for s in rows[0]]
        self.assertIn(", ".join(fields), " ".join(SKILL.split()))
        for number, row in enumerate(rows[2:], 1):
            self.assertEqual(len(row), len(fields))
            record = dict(zip(fields, (s.strip() for s in row)))
            self.assertTrue(all(record.values()))
            self.assertEqual(record["round"], str(number))
            self.assertEqual(record["quadrant-pick"], "ABA"[number - 1])
            self.assertEqual(record["move"], ("bell on loaf", "Come at 9", "black ink only")[number - 1])
            domain = record["domain"]
            axes = GUIDE.split(f"| {domain} | `", 1)[1].split("|", 1)[0]
            self.assertEqual(record["axes"], axes.replace("`", "").strip())
        self.assertIn("Round 4: expression open", example)

    def test_full_entry(self):
        entry = json.loads(GUIDE.split("```json", 1)[1].split("```", 1)[0])
        self.assertEqual(entry["presented"], list("ABCD"))
        self.assertIn(entry["chosen"], entry["presented"])
        self.assertEqual(entry["id"], f"{entry['domain']}-r{entry['round']}")


if __name__ == "__main__":
    unittest.main()

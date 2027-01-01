"""Check the record examples against the blank scaffolds (requires PyYAML)."""
import re
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def fields(record):
    return {key: fields(value) if isinstance(value, dict) else None
            for key, value in record.items()}


class Records(unittest.TestCase):
    def test_scaffolds(self):
        text = (ROOT / "references/records.md").read_text()
        examples = {}
        for block in re.findall(r"^```yaml\n(.*?)^```$", text, re.M | re.S):
            for key, value in yaml.safe_load(block).items():
                examples.setdefault(key, {}).update(value)
        paths = list((ROOT / "templates").glob("*.yaml"))
        self.assertEqual({p.stem.replace("-", "_") for p in paths}, set(examples))
        for path in paths:
            with self.subTest(template=path.name):
                key = path.stem.replace("-", "_")
                self.assertEqual(fields(yaml.safe_load(path.read_text())),
                                 {key: fields(examples[key])})

    def test_handoff(self):
        text = (ROOT / "SKILL.md").read_text().split("## 10. ")[1].split("## 11. ")[0]
        states = re.findall(r"\*\*([A-Z]+):?\*\*", text)
        report = yaml.safe_load((ROOT / "templates/cycle-report.yaml").read_text())["cycle_report"]
        self.assertIn("stop_reason", report)
        self.assertIn("checkpoint", report)
        self.assertEqual(set(report["episodes"]), {state.lower() for state in states})


if __name__ == "__main__":
    unittest.main()

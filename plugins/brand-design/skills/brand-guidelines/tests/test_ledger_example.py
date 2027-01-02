"""Exercise the first round from the guide with the plugin's actual ledger CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class FirstRound(unittest.TestCase):
    def test_capture(self):
        skill = Path(__file__).resolve().parents[1]
        guide = (skill / "references/the-loop.md").read_text(encoding="utf-8")
        blocks = guide.split("## Capture", 1)[1].split("## Drill-down", 1)[0].split("```json\n")
        examples = [json.loads(block.split("```", 1)[0]) for block in blocks[1:]]
        self.assertEqual(len(examples), 2, "Need a starting ledger and a choice")
        ledger, choice = examples
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "brand-corpus/00-sources/guidelines-elicitation.json"
            path.parent.mkdir(parents=True)

            def run(*args):
                return subprocess.check_output(
                    [sys.executable, "-I", str(skill.parents[1] / "scripts/guidelines_ledger.py"), *args],
                    cwd=root, text=True,
                )

            self.assertEqual(ledger["entries"], [])
            path.write_text(json.dumps(ledger), encoding="utf-8")
            run("coherence", "--domain", choice["domain"])
            ledger["entries"].append(choice)
            path.write_text(json.dumps(ledger), encoding="utf-8")
            run("validate")
            self.assertIn("direction chosen", run("coverage"))
            run("assemble", "--apply")
            docs = list(path.parents[1].rglob("*.md"))
            self.assertEqual(len(docs), 1)
            self.assertIn(choice["move"]["move"], docs[0].read_text(encoding="utf-8"))

            alt = Path(root) / "alt/00-sources/guidelines-elicitation.json"
            alt.parent.mkdir(parents=True)
            alt.write_bytes(path.read_bytes())
            self.assertIn("`guidelines_ledger.py assemble alt/00-sources/guidelines-elicitation.json --out alt`", guide)
            self.assertIn("`corpus_provenance.py ./alt`", guide)
            run("assemble", "alt/00-sources/guidelines-elicitation.json", "--out", "alt", "--apply")
            subprocess.run([sys.executable, "-I", skill.parents[1] / "scripts/corpus_provenance.py", "./alt"],
                           cwd=root, check=True)


if __name__ == "__main__":
    unittest.main()

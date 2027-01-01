"""Check the first export example against the form table and stamp record."""
import json
from pathlib import Path
import re
import shlex
import unittest

REFS = Path(__file__).parent / "references"


class Examples(unittest.TestCase):
    def test_verify(self):
        guide = (REFS / "stamping-and-hosts.md").read_text(encoding="utf-8")
        record = json.loads(guide.split("```json\n")[1].split("```")[0])
        form = record["stamped_with"]["form"]
        rows = [line.split("|") for line in guide.splitlines() if line.startswith("|")]
        column = rows[0].index(f" {form} ")
        output = next(row[column] for row in rows if row[1].strip() == "Output")
        root = output.strip(" `/").replace("NAME", "recipes")
        command, = re.findall(r"`([^`\n]*stamp\.py verify [^`\n]+)`", guide)
        self.assertEqual(shlex.split(command),
                         ["python3", "scripts/stamp.py", "verify", root, "--form", form])

    def test_preview(self):
        model = (REFS / "corpus-model.md").read_text(encoding="utf-8")
        naming = model.split("## Naming")[1].split("## ")[0]
        commands = re.findall(r"`([^`\n]*migrate\.py [^`\n]+)`", naming)
        self.assertEqual(len(commands), 2)
        preview, apply = commands
        self.assertEqual(shlex.split(preview), ["python3", "scripts/migrate.py", "book"])
        self.assertEqual(shlex.split(apply), shlex.split(preview) + ["--apply"])


if __name__ == "__main__":
    unittest.main()

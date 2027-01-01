"""Reconcile the worked example with its template and source fields."""
from pathlib import Path
import re
import unittest


class LetterExample(unittest.TestCase):
    def test_staged_letters(self):
        guide = Path(__file__).resolve().parents[1] / "references/generation-and-revision.md"
        text = guide.read_text(encoding="utf-8")
        match = re.search(r"Template: `([^`]+)`", text)
        self.assertIsNotNone(match, "missing letter template")
        template = match.group(1)
        self.assertIn("{name}", template)
        self.assertIn("{seat}", template)
        table = text[match.end():].split("\n\n")[1]
        rows = [line.strip("|").split("|") for line in table.splitlines()]
        self.assertEqual(len(rows), 7)  # Header, separator and five source rows.
        seen, blocked = set(), []
        for row in rows[2:]:
            key, name, seat, result = (cell.strip() for cell in row)
            self.assertTrue(key and name)
            self.assertNotIn(key, seen)
            seen.add(key)
            if seat:
                self.assertEqual(result, template.format(name=name, seat=seat))
            else:
                blocked.append(key)
                self.assertEqual(result, f"Blocked: source.csv, ID {key}, missing seat")
        self.assertEqual(len(blocked), 1)

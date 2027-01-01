"""The first wave and retry must both be usable from the blank council file."""
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def visibility(path, start):
    section = (ROOT / path).read_text(encoding="utf-8").split(start, 1)[1]
    table = section.strip().split("\n\n", 1)[0]
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in table.splitlines()]


class CouncilTemplate(unittest.TestCase):
    def test_blind_fan_out(self):
        contract = visibility("references/protocol.md", "Blind fan-out, one wave:")
        template = visibility("templates/COUNCIL.md", "Visibility matrix:")
        self.assertEqual(template, contract)
        rows = {row[0]: dict(zip(template[0], row)) for row in template[2:]}
        for seat in ("Seat, first wave", "Seat, isolated retry"):
            for field in ("Peer outputs", "Peer identities", "Moderator notes"):
                self.assertEqual(rows[seat][field], "no")
        self.assertEqual(rows["Seat, isolated retry"]["Own validation error"], "yes")

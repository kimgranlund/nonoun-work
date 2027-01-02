"""Check the documented sampler commands without starting a council."""
from pathlib import Path
import shlex
import unittest


class SampleCommands(unittest.TestCase):
    def test_sample_and_recheck_same_set(self):
        guide = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text()
        commands = [shlex.split(line) for line in guide.splitlines() if "stances.py " in line
                    and line.startswith("python3 ")]
        cli = ["python3", "../../scripts/stances.py"]
        self.assertEqual(commands, [cli + ["sample", "--n", "3", "--seed", "7:solving", "--out", "$OUT"],
                                    cli + ["check", "$OUT"]])

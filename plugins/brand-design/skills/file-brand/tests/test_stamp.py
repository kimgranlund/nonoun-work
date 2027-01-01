"""Run the guide's commands outside the plugin with a two-word brand and paths with spaces."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


class Stamp(unittest.TestCase):
    def test_commands(self):
        skill = Path(__file__).resolve().parents[1]
        guide = (skill / "SKILL.md").read_text(encoding="utf-8")
        lint, package, project, verify, check_project = [
            " ".join(command.split()) for command in re.findall(r"`(python3\s[^`]+)`", guide)]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            corpus = root / "brand corpus"
            for layer in ("00-sources", "01-foundation", "05-voice", "notes"):
                (corpus / layer).mkdir(parents=True)
                (corpus / layer / "sample.md").write_text("# Dock Bell\n")

            def run(command, **values):
                for key, value in dict(corpus=corpus.name, brand="Dock Bell", N="1", out="new release",
                                       repo_root=".", **values).items():
                    command = command.replace("<" + key + ">", value)
                result = subprocess.run(["bash", "-ec", command], cwd=root, text=True,
                                        env=dict(os.environ, CLAUDE_PLUGIN_ROOT=str(skill.parents[1])),
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                self.assertEqual(result.returncode, 0, result.stdout)
                return result.stdout

            run(lint)
            for form in ("plugin", "skill", "mcp", "project"):
                with self.subTest(form=form):
                    if form == "project":
                        run(project)
                        run(check_project)
                        folder = root / ".claude"
                    else:
                        output = run(package.replace("{plugin|skill|mcp}", form), form=form)
                        folder, = (root / "new release" / form).iterdir()
                        self.assertIn(str(folder.relative_to(root)), output)
                        run(verify.replace("<plugin|skill|mcp>", form), form=form,
                            package=str(folder.relative_to(root)))
                        self.assertEqual({p.parent.name for p in folder.rglob("sample.md")},
                                         {"00-sources", "01-foundation", "05-voice"})
                    record = json.loads((folder / "PROVENANCE.json").read_text())
                    self.assertEqual(record["corpus_stage"], {"number": 1, "name": "Seed"})
                    self.assertEqual(record["stamped_with"]["form"], form)


if __name__ == "__main__":
    unittest.main()

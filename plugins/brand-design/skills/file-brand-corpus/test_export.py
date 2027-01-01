"""Run the filing examples from a project outside the plugin, including a selective export."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


class Export(unittest.TestCase):
    def test_bakery(self):
        skill = Path(__file__).resolve().parent
        init, lint, build, share = re.findall(r"```sh\n(.*?)```", (skill / "SKILL.md").read_text(), re.S)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            corpus = root / "brand corpus"

            def run(block, status=0):
                result = subprocess.run(["bash", "-ec", block.replace("<corpus>", corpus.name)],
                                        cwd=root, env=dict(os.environ, CLAUDE_PLUGIN_ROOT=str(skill.parents[1])),
                                        text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                self.assertEqual(result.returncode, status, result.stdout)
                return result.stdout

            def pages(folder):
                site = json.loads((folder / "site/lib/sitemap.json").read_text())
                self.assertEqual(site["title"], "Dock Bell")
                return {p["path"] for section in site["sections"] for p in section["pages"]}

            notes = ["00-sources/" + name + ".md" for name in ("oven", "shift", "reserve")]
            work = ["01-foundation/position.md", "05-voice/tone.md"]
            for path in notes + work + ["README.md"]:
                (corpus / path).parent.mkdir(parents=True, exist_ok=True)
                (corpus / path).write_text("# Dock Bell\n")
            position = corpus / work[0]
            position.write_text("---\nsources: [00-sources/lost.md]\n---\n# Position\n")
            run(init)
            self.assertIn("lost.md", run(lint, 1))
            position.write_text("---\ncontributors: [Baker]\nsources: [" + ", ".join(notes) + "]\n---\n# Position\n")
            run(lint)
            run(build)
            self.assertEqual(pages(corpus), {"../" + p for p in notes + work})
            (corpus / "notes").mkdir()
            (corpus / "notes/private.md").write_text("# Private\n")
            self.assertIn("STOP", run(build, 1))
            run(share)
            handoff, = root.glob("brand-site.*")
            self.assertEqual(pages(handoff), {"../" + p for p in work})
            self.assertEqual({str(p.relative_to(handoff)) for p in handoff.rglob("*.md")}, set(work + ["README.md"]))


if __name__ == "__main__":
    unittest.main()

"""Run the documented /fix retry in a temporary shop, replacing only the agents."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL.parents[1] / "scripts"


class Retry(unittest.TestCase):
    def test_total(self):
        doc = (SKILL / "SKILL.md").read_text()
        with tempfile.TemporaryDirectory() as tmp:
            shop = Path(tmp).resolve() / "shop"
            task = shop / ".sdlc" / "total"
            task.mkdir(parents=True)
            env = dict(PATH=os.environ["PATH"], HOME=tmp, TMPDIR=tmp, SDLC_HEADLESS="1",
                       SDLC_ROUTING_REASON="One-line L1 total correction")

            def run(*args):
                result = subprocess.run(args, cwd=shop, env=env, input="", capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                return result.stdout.strip()

            def script(name, *args):
                return run(sys.executable, SCRIPTS / (name + ".py"), *args)

            run("git", "init", "-q")
            ticket = task / "handoff.md"
            ticket.write_text("""---
id: T-0001
slug: total
title: Fix total
type: bug
status: ready
size: L1
priority: P2
depends: []
created: 2027-01-01
---
## Goal
Charge for two items at 3 each.
""")
            total = shop / "total.py"
            total.write_text("print(0)\n")
            run("git", "add", ".")
            run("git", "-c", "user.name=Shop", "-c", "user.email=shop@example.invalid", "commit", "-qm", "Shop")
            step = Path(script("order", "records-dir", task)) / "step-1"
            step.mkdir(parents=True)
            handoff = step / "handoff.md"
            check = 'test "$(python3 total.py)" = 6'
            handoff.write_text(f"""## Task goal
Charge for two items.
## Step 1: Fix total
level: L1
### Do
Correct total.py.
### Acceptance criteria
- `{check}`
""")
            script("steps", "lint", handoff)
            lane, skip = [next(part for part in doc.split("`") if part.startswith(prefix))
                          for prefix in ("- lane: fix", "- skip: planner")]
            self.assertIn("reuse existing headings", doc)
            script("steps", "lane", task)
            skips = task / "skips.md"
            records = skips.read_text().replace("## Skipped", f"{lane}\n\n## Skipped")
            skips.write_text(records.rstrip() + f"\n{skip}\n")

            def dispatch(role, report, change=None):
                launch = json.loads(script("dispatch", "prepare", role, "L1", handoff))
                if change:
                    total.write_text(change)
                Path(launch["result"]).write_text(report)
                path = script("dispatch", "record", launch["dispatch_file"], "--agent-id", launch["name"],
                              "--tokens", "0", "--tool-uses", "0", "--duration-ms", "1").splitlines()[0]
                self.assertEqual(path, launch["result"])
                return Path(path)

            for attempt, change in enumerate(("print(3)", "print(2 * 3)")):
                dispatch("builder", "## Status\ndone\n## Changes\n- total.py\n", change)
                self.assertTrue(script("steps", "next", step).startswith("verify L1"))
                code = subprocess.run(["sh", "-c", check], cwd=shop, env=env).returncode
                verdict = "fail" if code else "pass"
                note = f"{check} exited {code}"
                report = dispatch("verifier", f"## Verdict\n{verdict}\n## Findings\n- {note}\n")
                self.assertTrue(script("steps", "next", step).startswith(("rebuild L1", "done")[attempt]))
                if not attempt:
                    handoff.write_text(handoff.read_text() + f"\n## Previous attempt\n{note}\n")
            runs = [json.loads(line) for line in (step / "runs.jsonl").read_text().splitlines()]
            checks = [step / row["file"] for row in runs if row["role"] == "verifier"]
            self.assertEqual([p.read_text().split("## Verdict\n")[1].splitlines()[0] for p in checks],
                             ["fail", "pass"])
            self.assertEqual(report, checks[1])
            script("tickets", "--root", ".sdlc", "close", "total", "--changed", "Charge for both items")
            self.assertIn("status: done", ticket.read_text())
            self.assertIn("## Outcome", ticket.read_text())
            self.assertIn("lane: fix L1", ticket.read_text())
            self.assertNotIn("read the result from `<role>-<level>.md`", doc,
                             f"That reads {checks[0].name}, but the pass is in {report.name}")
            for token in ("result path", "rebuild", "verify L1", "`done`", "## Previous attempt"):
                self.assertIn(token, doc)


if __name__ == "__main__":
    unittest.main()

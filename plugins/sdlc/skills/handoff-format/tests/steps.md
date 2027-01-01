# Two steps from one brief

From the skill folder, run `python3 -B -m doctest tests/steps.md` with SDLC installed.
Fill the templates and run the printed split command against a synthetic planner result.

```pycon
>>> import re, subprocess, tempfile
>>> from pathlib import Path
>>> skill = Path.cwd()
>>> guide = (skill / "SKILL.md").read_text(encoding="utf-8")
>>> def template(heading):
...     return guide.split("## " + heading + " (", 1)[1].split("```", 2)[1].strip()
>>> brief, step = template("Task handoff"), template("Step handoff")
>>> "## Acceptance criteria\n- [ ] `<command>` exits 0" in brief
True
>>> def block(n, name, change, check):
...     label = f"## Step {n}: {name}"
...     return (label + step.split("## Step <n>: <title>")[1]
...             .replace("level: L<n>", "level: L1")
...             .replace("### Read first\n- `<path>`\n", "")
...             .replace("<change, paths and limits>", change)
...             .replace("<command>", check))
>>> catalog = block(1, "Catalog", "Add tea to prices only.", "grep -qx tea prices")
>>> till = block(2, "Till", "Show tea on menu only.", "grep -qx tea menu")
>>> goal = "## Goal\nSell tea."
>>> header = "<!-- role=planner level=L2 model=fixture effort=high -->"
>>> plan = "\n\n".join([header, goal, catalog, till, "## Assumptions\nNone", "## Risks\nNone"])
>>> command, = re.findall(r"`(python3 [^`]+ split <task dir>)`", guide)
>>> with tempfile.TemporaryDirectory() as tmp:
...     root = Path(tmp).resolve()
...     task = root / ".sdlc/sell-tea"
...     records = root / ".sdlc/runtime/tasks/sell-tea"
...     task.mkdir(parents=True)
...     records.mkdir(parents=True)
...     _ = (task / "handoff.md").write_text(goal + "\n\n## Context\nTask only.\n")
...     _ = (records / "planner-L2.md").write_text(plan + "\n")
...     args = [arg.replace("${CLAUDE_PLUGIN_ROOT}", str(skill.parents[1]))
...             for arg in command.removesuffix(" <task dir>").split()]
...     paths = subprocess.check_output([*args, task], cwd=root, text=True).splitlines()
...     for n, expected in enumerate((catalog, till), 1):
...         path = records / f"step-{n}/handoff.md"
...         assert root / paths[n-1] == path
...         assert path.read_text().strip() == "## Task goal\nSell tea.\n\n" + expected
...         assert "`grep -qx tea " in expected

```

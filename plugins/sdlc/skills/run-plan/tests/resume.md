# Restart in a consumer checkout

Run `python3 -B -m doctest tests/resume.md` from this skill folder.
Use the installed validator's sample with new tickets. No measures run.
A fresh process must see the stop until the guide's command clears it.

```pycon
>>> import os, re, shlex, subprocess, sys, tempfile
>>> from pathlib import Path
>>> scripts = Path.cwd().parents[1] / "scripts"
>>> sys.path.insert(0, str(scripts))
>>> from plan_check import GOOD_PLAN, GOOD_PLAN_PATH
>>> rules = Path("references/run-rules.md").read_text()
>>> resume, = re.findall(r"`(python3 SCRIPTS/plan_done.py resume PD)`", rules)
>>> "source checkout" in rules and "Never parallelize writers of the same file" in rules
True
>>> with tempfile.TemporaryDirectory() as folder:
...     plan = Path(folder, GOOD_PLAN_PATH)
...     plan.parent.mkdir(parents=True)
...     _ = plan.write_text(re.sub(r"ticket: T-(\d+)", r"ticket: new chore sample-\1", GOOD_PLAN))
...     def run(*args):
...         return subprocess.run(args, cwd=folder, env=dict(PATH=os.environ["PATH"], HOME=folder),
...                               capture_output=True, text=True, timeout=20).returncode
...     cmd = ["python3", str(scripts / "plan_done.py")]
...     run(*cmd, "stop", GOOD_PLAN_PATH, "--reason", "pause")
...     run(*cmd, GOOD_PLAN_PATH, "--records-only")
...     run(*(word.replace("SCRIPTS", str(scripts)).replace("PD", GOOD_PLAN_PATH) for word in shlex.split(resume)))
...     run(*cmd, GOOD_PLAN_PATH, "--records-only")
0
4
0
1

```

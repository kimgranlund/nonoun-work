# Finding number to record line

Run `python3 -B -m doctest tests/records.md` from this skill with the installed plugin.
Use a synthetic snapshot. Never inspect or signal running processes.

```pycon
>>> import json, subprocess, tempfile, re
>>> from pathlib import Path
>>> skill = Path.cwd()
>>> text = (skill / "SKILL.md").read_text(encoding="utf-8")
>>> pointer, = re.findall(r"`([^`]+findings.jsonl):<line>`", text)
>>> child = dict(pid=42, cpu=0, age_s=600, cmd="cat", work=None, stat="S")
>>> role = dict(pid=40, repo="demo", age_s=600, children=[child], transcript_age_s=1, child_change_age_s=1)
>>> snapshot = dict(roles=[role], checks=[], tickets=[], loose=[], load1=0, cores=2, top=[], durations={})
>>> with tempfile.TemporaryDirectory() as folder:
...     state = Path(folder, ".sdlc/runtime/fleet-doctor")
...     state.mkdir(parents=True)
...     _ = (state / "snapshot.json").write_text(json.dumps(snapshot))
...     output = subprocess.check_output(["python3", skill.parents[1] / "scripts/fleet_doctor.py", "detect"], cwd=folder, text=True)
...     hit = json.loads(Path(folder, pointer).read_text().splitlines()[0])
...     hit["rule"], hit["pid"], "1. stdin-wait" in output
('stdin-wait', 42, True)

```

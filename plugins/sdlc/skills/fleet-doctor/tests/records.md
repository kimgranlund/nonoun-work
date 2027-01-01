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

## Registry order

List the reporting project second. Run the documented commands with an empty
process table and no access to host tools. Only the reporting project may
receive a snapshot, and both active paths must contribute statistics.

```pycon
>>> import shlex, sys
>>> commands = re.findall(r"`python3 (\S+\.py) ([^`]+)`", text)
>>> def run(verb, *others):
...     script, tail = next((s,t) for s,t in commands if t.startswith(verb))
...     args = shlex.split(tail.replace("<repo>...", ""))
...     script = script.replace("${CLAUDE_PLUGIN_ROOT}", str(skill.parents[1]))
...     return subprocess.check_output([sys.executable, script, *args, *others], cwd=here, env=env, text=True)
>>> with tempfile.TemporaryDirectory() as folder:
...     root = Path(folder).resolve()
...     here, peer = root / "app", root / "peer repo"
...     for repo in (peer, here):
...         (repo / ".sdlc").mkdir(parents=True)
...     for name, status in (("env", 0), ("git", 1)):
...         stub = root / name
...         _ = stub.write_text(f"#!/bin/sh\nexit {status}\n")
...         stub.chmod(0o700)
...     env = dict(HOME=str(root), PATH=str(root))
...     repos = [dict(name=n, path=str(p), factory=n+"-factory", status="active") for n,p in [("api",peer), ("app",here)]]
...     _ = (here / ".sdlc/fleet.json").write_text(json.dumps(dict(repos=repos)))
...     active = [row.split(None, 3)[3] for row in run("show --active").splitlines()]
...     file = Path(run("collect", *(p for p in active if p != str(here))).strip())
...     snap = json.loads(file.read_text())
...     snap["this_repo"] == str(here), set(snap["durations"]) == set(active), (peer / ".sdlc/runtime").exists()
...     _ = run("detect")
...     (here / ".sdlc/fleet.json").unlink()
...     file == Path(run("collect").strip())
...     _ = run("detect")
(True, True, False)
True

```

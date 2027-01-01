# Morning report

From this skill folder run `python3 -B -m doctest tests/records.md`.
Run the documented morning view twice in a fresh project. A matching
attempt identifies this thread. Removing the match must remove the current role.

```pycon
>>> import datetime, json, re, subprocess, sys, tempfile
>>> from pathlib import Path
>>> skill = Path.cwd()
>>> text = (skill / 'SKILL.md').read_text()
>>> '`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/report.py render' in text
True
>>> flags, = re.findall(r'`(tasks --since 2h --evidence)`', text)
>>> 'parent_pid' in text and 'CLAUDE_PID' in text
True
>>> tmp = tempfile.TemporaryDirectory()
>>> root = Path(tmp.name).resolve()
>>> def put(path, data):
...     file = root / '.sdlc' / path
...     file.parent.mkdir(parents=True, exist_ok=True)
...     file.write_text(data)
>>> now = datetime.datetime.now(datetime.timezone.utc).isoformat()
>>> put('.0001-copy/handoff.md', '---\nid: T-0001\nstatus: done\n---\n')
>>> put('runtime/tasks/0001-copy/solo-L1.attempt.json', json.dumps(dict(status='completed', finished_at=now)))
>>> put('0002-print/handoff.md', '---\nid: T-0002\nstatus: claimed\n---\n')
>>> put('runtime/tasks/0002-print/builder-L2.attempt.json', json.dumps(dict(role='builder', level='L2', status='running', parent_pid=42, started_at=now)))
>>> put('0003-mail/handoff.md', '---\nid: T-0003\nstatus: blocked\n---\nBlocked: missing approval\n')
>>> _ = (root / 'sitecustomize.py').write_text("import os, subprocess\nos.kill = lambda *a: None\ndef unavailable(*a, **kw): raise FileNotFoundError()\nsubprocess.Popen = unavailable\n")
>>> def tasks(pid):
...     env = dict(HOME=str(root), PYTHONPATH=str(root), CLAUDE_PID=pid)
...     return subprocess.check_output([sys.executable, str(skill.parents[1] / 'scripts/report.py'), 'render', *flags.split()], env=env, cwd=root, text=True)
>>> report = tasks('42')
>>> 'recent: closed ticket T-0001' in report and 'now: building task T-0002' in report and 'T-0003' not in report
True
>>> 'now: none' in tasks('43')
True
>>> tmp.cleanup()

```

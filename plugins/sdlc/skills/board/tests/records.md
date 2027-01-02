# A blocked ticket without a plan

Run `python3 -B -m doctest tests/records.md` from this skill folder.
Pass the example waiting line as one argument. The step alone cannot
explain the stop. The selector must match the whole numbered folder.

```pycon
>>> import re, subprocess, sys, tempfile
>>> from pathlib import Path
>>> skill = Path.cwd()
>>> text = (skill / 'SKILL.md').read_text()
>>> '`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/board.py' in text
True
>>> line, = re.findall(r'`(Waiting on: T-0003 stopped, missing approval)`', text)
>>> folder, = re.findall(r'`--task (0003-mail)`', text)
>>> with tempfile.TemporaryDirectory() as tmp:
...     task = Path(tmp) / '.sdlc' / folder
...     task.mkdir(parents=True)
...     _ = (task / 'handoff.md').write_text('---\nid: T-0003\nstatus: blocked\n---\nBlocked: missing approval\n')
...     _ = (Path(tmp) / 'sitecustomize.py').write_text("import subprocess\ndef unavailable(*a, **kw): raise FileNotFoundError()\nsubprocess.Popen = unavailable\n")
...     env = dict(HOME=tmp, PYTHONPATH=tmp)
...     command = [sys.executable, str(skill.parents[1] / 'scripts/board.py'), '--waiting', line, '--task', folder]
...     reply = subprocess.check_output(command, cwd=tmp, text=True, env=env)
>>> reply.splitlines()[0] == line and '| blocked |' in reply and 'not planned' in reply and 'running' not in reply
True

```

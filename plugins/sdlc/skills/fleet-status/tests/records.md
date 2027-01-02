# An offline fleet

From this skill folder run `python3 -B -m doctest tests/records.md`.
Use the documented registry and option with external commands disabled.

```pycon
>>> import re, subprocess, sys, tempfile
>>> from pathlib import Path
>>> skill = Path.cwd()
>>> text = (skill / 'SKILL.md').read_text()
>>> '`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/fleet_status.py render' in text
True
>>> registry, = re.findall(r'`({"repos":.*?})`', text)
>>> flag, = re.findall(r'^\| `(--no-gh)`', text, re.M)
>>> with tempfile.TemporaryDirectory() as tmp:
...     root = Path(tmp)
...     task = root / '.sdlc/0003-mail'
...     task.mkdir(parents=True)
...     _ = (task / 'handoff.md').write_text('---\nid: T-0003\ntitle: Mail\nstatus: blocked\n---\nBlocked: missing approval\n')
...     _ = (root / '.sdlc/fleet.json').write_text(registry)
...     _ = (root / 'sitecustomize.py').write_text("import os, subprocess\nos.getloadavg = lambda: (0,0,0)\ndef unavailable(*a, **kw): raise FileNotFoundError()\nsubprocess.Popen = unavailable\n")
...     args = [sys.executable, str(skill.parents[1] / 'scripts/fleet_status.py'), 'render', flag]
...     reply = subprocess.check_output(args, cwd=tmp, text=True, env=dict(HOME=tmp, PYTHONPATH=tmp))
...     handoff = task / 'handoff.md'
...     _ = handoff.write_text(handoff.read_text() + 'owner: factory\n')
...     args += ['--repos', 'app', '--ping', '--since', 'last']
...     factory = subprocess.check_output(args, cwd=tmp, text=True, env=dict(HOME=tmp, PYTHONPATH=tmp))
>>> 'PRs not checked' in reply and 'T-0003' in reply.partition('Moving')[0] and 'decision' in reply and '[0003-mail]' in reply
True
>>> 'blocked, owner factory' in factory and 'missing approval' not in factory
True
>>> 'question' in factory and 'decision' not in factory
True

```

A display-only question cannot carry the missing reason. Include the stop
in the output before the no-questions exit.

```pycon
>>> output = text.split('## 2. Print it')[1].split('## 3. Ask once')[0]
>>> all(word in output for word in ('factory-owned', 'handoff.md', 'reason unknown', 'even when no question'))
True

```

# One question for the counter

From this skill folder run `python3 -B -m doctest tests/records.md` with the installed SDLC scripts.

Staff use a single offline till. Only the handling of a duplicate hold is open.
The instructions must allow one question, even with the deeper guide open.

```pycon
>>> from pathlib import Path
>>> import re, shlex, subprocess, tempfile
>>> skill = Path.cwd()
>>> text = (skill / "SKILL.md").read_text(encoding="utf-8")
>>> method = text.split("## Method")[1].split("## Write it down")[0]
>>> "one question" in method
True
>>> guide = (skill / "references/best-practices.md").read_text(encoding="utf-8")
>>> [re.search(r"Round 1 =|Never drip single|Never trickle one", part) for part in (method, guide)]
[None, None]

```

The records command must be allowed and take a task directory. Run it from a
new shop with the default layout. It should resolve the records under runtime.

```pycon
>>> command, = re.findall(r"`(python3 [^`]+ records-dir [^`]+)`", text)
>>> prefix, task = command.split(" records-dir ")
>>> "Bash(" + prefix + ":*)" in text.split("---")[1]
True
>>> task
'<task-dir>'
>>> with tempfile.TemporaryDirectory() as folder:
...     root = Path(folder).resolve()
...     (root / ".sdlc/holds").mkdir(parents=True)
...     args = [s.replace("${CLAUDE_PLUGIN_ROOT}", str(skill.parents[1]))
...             for s in shlex.split(command.replace(task, ".sdlc/holds"))]
...     result = subprocess.check_output(args, cwd=root, text=True)
...     Path(result.strip()) == root / ".sdlc/runtime/tasks/holds"
True

```

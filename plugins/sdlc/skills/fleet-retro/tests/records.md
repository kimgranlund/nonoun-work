# Verify the recorded value

Run `python3 -B -m doctest tests/records.md` from this skill with the installed plugin.
Exercise the documented check on a real number and a planted false claim.

```pycon
>>> import re, shlex, subprocess, tempfile
>>> from pathlib import Path
>>> skill = Path.cwd()
>>> text = (skill / "SKILL.md").read_text(encoding="utf-8")
>>> check, = re.findall(r"`(python3 -I -c [^`]+)`", text)
>>> with tempfile.TemporaryDirectory() as folder:
...     fp = Path(folder, "two runs.json")
...     _ = fp.write_text('{"runs":{"total":2}}')
...     args = [s.replace("${CLAUDE_PLUGIN_ROOT}", str(skill.parents[1])).replace("<file>", str(fp)).replace("<path>", "runs.total") for s in shlex.split(check)]
...     [subprocess.run(args[:-1] + [claim], cwd=folder).returncode for claim in ("2", "3")]
[0, 1]

```

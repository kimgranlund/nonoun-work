# A standalone shop topic

Run `python3 -B -m doctest tests/shop.md` from this skill folder with SDLC installed.

```pycon
>>> import json, shlex, subprocess, tempfile
>>> from pathlib import Path
>>> skill = Path.cwd()
>>> text = (skill / "SKILL.md").read_text(encoding="utf-8")
>>> sample = json.loads(text.split("```jsonc")[1].split("```")[0])
>>> with tempfile.TemporaryDirectory() as tmp:
...     path = Path(tmp) / "manifest-v1.json"
...     _ = path.write_text(json.dumps(sample), encoding="utf-8")
...     subprocess.run(["python3", "scripts/coverage_check.py", path, "--strict"], capture_output=True).returncode
0
>>> command, = [part for part in text.split("`") if " records-dir " in part]
>>> "Bash(" + command.split(" records-dir ")[0] + ":*)" in text.split("---")[1]
True
>>> args = shlex.split(command.replace("<task dir>", ".sdlc/sales"))
>>> with tempfile.TemporaryDirectory() as tmp:
...     root = Path(tmp).resolve()
...     path = subprocess.check_output([s.replace("${CLAUDE_PLUGIN_ROOT}", str(skill.parents[1])) for s in args], cwd=root, text=True)
...     Path(path.strip()) == root / ".sdlc/runtime/tasks/sales"
True

```

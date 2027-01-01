# Two runs below the detector threshold

Run `python3 -B -m doctest tests/records.md` from this skill with the installed plugin.
Follow the three commands in a disposable project. A legacy id counts from zero.
The blank first line tests physical line numbering.

```pycon
>>> import json, re, shlex, subprocess, tempfile
>>> from pathlib import Path
>>> skill = Path.cwd()
>>> text = (skill / "SKILL.md").read_text(encoding="utf-8")
>>> stage = text.split("## 1. Ingest and detect")[1].split("## 2. Diagnose")[0]
>>> commands = re.findall(r"`(python3 [^`]+)`", stage)
>>> def run(command, root):
...     command = command.replace(" [--lanes-dir DIR]...", "").replace("--max N", "--max 5")
...     args = [s.replace("${CLAUDE_PLUGIN_ROOT}", str(skill.parents[1])).replace("<target>", str(root)) for s in shlex.split(command)]
...     return subprocess.check_output(args, cwd=root, text=True).strip()
>>> with tempfile.TemporaryDirectory() as folder:
...     root = Path(folder).resolve()
...     log = root / ".sdlc/runtime/tasks/demo/step-1/runs.jsonl"
...     log.parent.mkdir(parents=True)
...     _ = log.write_text("\n" + "".join(json.dumps(dict(role="builder", attempt_id=i, note="same successful work")) + "\n" for i in ("first", "second")))
...     events, findings, clusters = [run(c, root) for c in commands]
...     ids = [json.loads(line)["attempt_id"] for line in Path(events).read_text().splitlines()]
...     lines = [int(i.split("#")[-1]) + 1 for i in ids]
...     json.loads(clusters), lines, [json.loads(log.read_text().splitlines()[n-1])["attempt_id"] for n in lines]
([], [2, 3], ['first', 'second'])
>>> all(token in stage for token in ("R/report.md", "file:line", "both", "without clusters"))
True
>>> "runs.jsonl#N` points to line N+1" in text
True

```

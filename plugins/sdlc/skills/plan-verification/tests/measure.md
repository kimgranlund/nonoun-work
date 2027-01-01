# Run from the skill folder with `python3 -B -m doctest tests/measure.md`

Exercise the published measure with the stated inputs, then repair the last test.

```pycon
>>> from pathlib import Path
>>> import re, shlex, subprocess, tempfile
>>> text = Path("references/outcome-block.md").read_text(encoding="utf-8")
>>> command, before, target = re.search(r"Measured by: `([^`]+)`, before: (\d+), target: (\d+)", text).groups()
>>> done, = re.findall(r"`Done when: ([^`]+)`", text)
>>> done.startswith("measure reads " + target + " ")
True
>>> rows = re.findall(r"`(\w+ (?:FAIL|PASS))`", text)
>>> def measure(root, cases):
...     (Path(root) / "control.txt").write_text("\n".join(cases) + "\n", encoding="utf-8")
...     return subprocess.check_output(shlex.split(command), cwd=root, text=True).strip()
>>> with tempfile.TemporaryDirectory() as root:
...     measure(root, rows) == before == "2"
...     measure(root, [row.replace("PASS", "FAIL") for row in rows]) == target == "3"
True
True

```

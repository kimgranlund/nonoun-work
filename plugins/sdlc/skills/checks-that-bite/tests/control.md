# Run from the skill folder with `python3 -B -m doctest tests/control.md`

Try the two assertions in the guide on the same fault and after recovery.

```pycon
>>> from pathlib import Path
>>> import re, subprocess, tempfile
>>> text = Path("SKILL.md").read_text(encoding="utf-8")
>>> weak, fixed = re.findall(r"`(inc\(-1\) == [^`]+)`", text)
>>> def cases(step, assertion):
...     def inc(n): return n + step
...     return inc(0) == 1, inc(1) == 2, eval(assertion, {"inc": inc, "__builtins__": {}})
>>> for assertion in weak, fixed:
...     print([cases(step, assertion) for step in (1, 2, 1)])
[(True, True, True), (False, False, True), (True, True, True)]
[(True, True, True), (False, False, False), (True, True, True)]

```

Run the actual absence guard. Only a successful search with no match qualifies.

```pycon
>>> guard, = re.findall(r"`(if grep [^`]+)`", text)
>>> def absent(path, pat):
...     args = ["sh", "-ec", 'path=$1; pat=$2; ' + guard, "sh", str(path), pat]
...     return subprocess.run(args, capture_output=True).returncode == 0
>>> with tempfile.TemporaryDirectory() as root:
...     file = Path(root) / "file with spaces"
...     file.write_text("hit", encoding="utf-8")
...     [absent(file, pat) for pat in ("miss", "hit", "[")]
...     absent(file.with_name("missing"), "hit")
3
[True, False, False]
False

```

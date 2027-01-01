# One wish, one handoff

Run `python3 -B -m doctest tests/shop.md` from this skill folder with SDLC installed.
Follow the returned path even when ticket folders get a numeric prefix.

```pycon
>>> from pathlib import Path
>>> import shlex, subprocess, tempfile
>>> text = Path("SKILL.md").read_text(encoding="utf-8")
>>> write = text.split("## 5. Write it down")[1].split("```")[0]
>>> "path printed by `new`" in write and "<work root>/<slug>" not in write
True
>>> create, = [part for part in text.split("`") if " new <type>" in part]
>>> args = [s.replace("${CLAUDE_PLUGIN_ROOT}", str(Path.cwd().parents[1])) for s in shlex.split(create)]
>>> def ticket(extra):
...     with tempfile.TemporaryDirectory() as tmp:
...         cmd = args[:-3] + ["feature", "cart", "Show cart count"] + extra
...         path = subprocess.run(cmd, cwd=tmp, text=True, capture_output=True, check=True).stdout.strip()
...         handoff = Path(tmp) / path
...         return handoff.parent.name, "id: T-0001" in handoff.read_text(encoding="utf-8")
>>> ticket([])
('cart', True)
>>> ticket(["--numbered"])
('0001-cart', True)

```

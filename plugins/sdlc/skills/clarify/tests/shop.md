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
>>> budget, = [part for part in write.split("`") if "budget.py set " in part]
>>> def ticket(extra):
...     with tempfile.TemporaryDirectory() as tmp:
...         cmd = args[:-3] + ["feature", "cart", "Show cart count"] + extra
...         path = subprocess.run(cmd, cwd=tmp, text=True, capture_output=True, check=True).stdout.strip()
...         handoff = Path(tmp) / path
...         cmd = shlex.split(budget.replace("<task dir>", str(handoff.parent.relative_to(tmp))).replace("<level>", "L2"))
...         cmd[1] = cmd[1].replace("${CLAUDE_PLUGIN_ROOT}", str(Path.cwd().parents[1]))
...         _ = subprocess.run(cmd, cwd=tmp, capture_output=True, check=True)
...         return handoff.parent.name, all(key in handoff.read_text(encoding="utf-8") for key in ("id: T-0001", "budget_usd: 30"))
>>> ticket([])
('cart', True)
>>> ticket(["--numbered"])
('0001-cart', True)

```

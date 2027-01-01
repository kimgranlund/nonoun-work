# Preview a close without a verifier

Run `python3 -B -m doctest tests/shop.md` from this skill folder with SDLC installed.
Only use the reason route for work already delivered elsewhere.

```pycon
>>> from pathlib import Path
>>> import shlex, subprocess, tempfile
>>> text = Path("references/procedures.md").read_text(encoding="utf-8")
>>> preview, = [part for part in text.split("`") if " close " in part and "--reason" in part and "--dry-run" in part]
>>> args = [s.replace("${CLAUDE_PLUGIN_ROOT}", str(Path.cwd().parents[1])) for s in shlex.split(preview.replace("<folder>", "cart").replace("<sha>", "abc1234"))]
>>> with tempfile.TemporaryDirectory() as tmp:
...     def run(cmd):
...         return subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, check=True).stdout
...     path = run(args[:args.index("close")] + ["new", "feature", "cart", "Show cart count"])
...     handoff = Path(tmp) / path.strip()
...     before = handoff.read_bytes()
...     "expect " in run(args) and handoff.read_bytes() == before
...     _ = run([arg for arg in args if arg != "--dry-run"])
...     after = handoff.read_text(encoding="utf-8")
...     all(token in after for token in ("status: done", "## Outcome", "abc1234"))
True
True
>>> example, = [part for part in Path("SKILL.md").read_text(encoding="utf-8").split("`") if part.startswith("close board-crash ") and "--ack-warnings" in part]
>>> "--filer" in shlex.split(example)
True

```

# Preview and repeat setup

Run `python3 -B -m doctest tests/onboard.md` from this skill folder with the plugin installed.
Read the commands from the workflow. On Codex, exit 3 leaves no mode to pass.

```pycon
>>> import os, re, shlex, subprocess, tempfile
>>> from pathlib import Path
>>> skill = Path.cwd()
>>> guide = (skill / "SKILL.md").read_text(encoding="utf-8")
>>> commands = re.findall(r"`onboard\.py ([^`]+)`", guide.split("Workflow:")[1].split("Rules:")[0])
>>> prefix, = re.findall(r'`(python3 "[^`]+/scripts/onboard.py")`', guide)
>>> args = [s.replace("${CLAUDE_PLUGIN_ROOT}", str(skill.parents[1])) for s in shlex.split(prefix)]
>>> def run(command, code=0):
...     assert command in commands, command
...     result = subprocess.run(args + shlex.split(command), cwd=root,
...         env=dict(os.environ, SDLC_BACKEND="codex", PYTHONDONTWRITEBYTECODE="1"), capture_output=True, text=True)
...     assert result.returncode == code, result
...     return result.stdout
>>> def files():
...     return {p.relative_to(root): p.read_bytes() for p in root.rglob("*")
...             if ".git" not in p.relative_to(root).parts and p.is_file()}
>>> project = tempfile.TemporaryDirectory()
>>> root = Path(project.name)
>>> _ = subprocess.run(["git", "init", "-q"], cwd=root, check=True)
>>> for name in ("AGENTS.md", "CLAUDE.md"):
...     _ = (root / name).write_bytes(b"Keep all work offline.\n")
>>> original = files()
>>> _ = run("ask", 3)
>>> _ = run("start --preview")
>>> assert files() == original
>>> _ = run("start --yes")
>>> after = files()
>>> assert all(after[p].startswith(original[p]) for p in original)
>>> _ = run("ask", 3)
>>> assert "Nothing to change." in run("start --preview")
>>> _ = run("check")
>>> assert files() == after

```

A requested repair must appear in the preview even when it is the only change.

```pycon
>>> stub = root / "CLAUDE.md"
>>> _ = stub.write_bytes(stub.read_bytes().replace(b"@AGENTS.md", b"@custom.md"))
>>> edited = files()
>>> assert not run("setup --dry-run")
>>> assert "-@custom.md" in run("setup --dry-run --force")
>>> assert files() == edited
>>> project.cleanup()

```

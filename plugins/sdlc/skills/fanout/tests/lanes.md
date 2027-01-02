# Two writers, one lane

Run `python3 -B -m doctest tests/lanes.md` here with SDLC installed.
Read the dry run's lane arguments. A and B append to the same file. C is independent.

```pycon
>>> from pathlib import Path
>>> import os, re, subprocess, tempfile
>>> skill = Path.cwd()
>>> example, = re.findall(r"`fanout.py run ([a-z]+=T-0101[,T0-9-]* [a-z]+=T-\d+) --dry-run`", (skill / "SKILL.md").read_text())
>>> specs = example.split()
>>> [lane.split("=")[1] for lane in specs]
['T-0101,T-0102', 'T-0103']

```

Use a local program in place of the agents. The second writer must see the
first ticket's changes before it starts. Check both files after settlement.

```pycon
>>> driver = """
... set -eu
... case "$FANOUT_TICKET" in
...   T-0101) echo A >> shared ;;
...   T-0102) test "$(cat shared)" = A && echo B >> shared || exit 1 ;;
...   T-0103) echo C > other ;;
... esac
... """
>>> def trial(home):
...     repo = home / "sample"
...     repo.mkdir()
...     env = dict(PATH=os.environ["PATH"], HOME=str(home), TMPDIR=str(home),
...                GIT_CONFIG_NOSYSTEM="1", SDLC_GATE_DIR=str(home / "gates"))
...     def run(*args):
...         result = subprocess.run(args, cwd=repo, env=env, text=True, capture_output=True, timeout=60)
...         if result.returncode:
...             raise ValueError(result.stdout + result.stderr)
...     for i, slug in enumerate(("first", "second", "third"), 1):
...         folder = repo / ".sdlc" / slug
...         folder.mkdir(parents=True)
...         _ = (folder / "handoff.md").write_text(
...             f"---\nid: T-010{i}\ntitle: {slug}\ntype: chore\nstatus: ready\nsize: L1\n"
...             f"priority: P2\ndepends: []\ncreated: 2026-01-01\n---\n\n## Goal\n{slug}\n")
...     run("git", "init", "-q", "-b", "main")
...     run("git", "config", "user.name", "Sample")
...     run("git", "config", "user.email", "sample@example.invalid")
...     run("git", "add", ".sdlc")
...     run("git", "commit", "-qm", "sample")
...     fanout = ["python3", str(skill.parents[1] / "scripts/fanout.py")]
...     args = ["run", *specs, "--integration", "wave", "--driver", driver,
...             "--stagger", "0", "--no-gate-lock", "--gate", "test -f shared || test -f other"]
...     run(*fanout, *args, "--dry-run")
...     run(*fanout, *args)
...     run(*fanout, "settle", "wave")
...     return [(repo / path).read_text().splitlines() for path in ("shared", "other")]
>>> with tempfile.TemporaryDirectory() as home:
...     trial(Path(home).resolve())
[['A', 'B'], ['C']]

```

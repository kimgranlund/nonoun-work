"""Run the guide's Bash blocks with a file-only origin and disposable HOME."""

import os
from pathlib import Path
import re
import subprocess
import tempfile

guide = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text()
setup, checkout, inspect, migrate, remove = re.findall(r"^ *```sh\n(.*?)^ *```", guide, re.M | re.S)


def run(command, cwd, success=True):
    result = subprocess.run(["bash", "-ec", command], cwd=cwd, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if (result.returncode == 0) != success:
        raise AssertionError((command, result.stdout))
    return result.stdout


with tempfile.TemporaryDirectory(prefix="layout test ") as folder:
    root = Path(folder)
    env = dict(PATH=os.environ["PATH"], HOME=folder, GIT_CONFIG_NOSYSTEM="1",
               GIT_ALLOW_PROTOCOL="file", url=str(root / "source"))
    run("""git config --global user.name Test
git config --global user.email test@example.org
git init -b main source
cd source
echo cache >.gitignore
echo base >file
git add .
git commit -m base""", root)
    fresh = root / "fresh"
    fresh.mkdir()
    run(setup, fresh)
    run(checkout, fresh)
    main = fresh / "project/main"
    run("git rev-parse --verify origin/main && git worktree add ../feature -b feature", main)
    ignored = main.parent / "feature/cache"
    ignored.write_text("needed")
    run(remove, main, success=False)
    assert ignored.read_text() == "needed"
    ignored.unlink()
    run(remove, main)
    assert not run("git branch --list feature", main)
    run("git worktree add ../feature -b feature && git -C ../feature commit --allow-empty -m local", main)
    run(remove, main, success=False)
    run("git rev-parse --verify feature", main)
    assert (main.parent / "feature/.git").is_file()

    run("""git clone "$url" old
cd old
git switch -c topic
git commit --allow-empty -m local
echo saved >>file
git stash
echo staged >>file
git add file
echo working >>file
echo private >cache
echo new >.untracked""", root)
    before = run(inspect, root)
    snapshot = """git for-each-ref --format="%(refname) %(objectname) %(upstream)" refs/heads
git stash list
git diff --cached
git diff
git status --short --ignored --untracked-files=all"""
    expected = run(snapshot, root / "old")
    run(migrate, root)
    run("diff -r --no-dereference --exclude=.git old project/topic", root)
    topic = root / "project/topic"
    assert run(snapshot, topic) == expected
    assert run("git branch --show-current", topic) == b"topic\n"
    assert run("git rev-parse --git-common-dir", topic).strip() == os.fsencode((root / "project/.bare").resolve())
    assert run("git branch --show-current", root / "project/main") == b"main\n"
    run(migrate, root, success=False)  # refuse an existing destination
    assert run(inspect, root) == before
    assert run(snapshot, root / "old") == expected

    # Follow the main-only variant: omit the second add, then substitute main.
    single = root / "single"
    single.mkdir()
    run('git clone "$url" old && echo pending >>old/file', single)
    run(migrate.replace("git -C project worktree add main main &&", "").replace("topic", "main"), single)
    only = single / "project/main"
    assert run(snapshot, only) == run(snapshot, single / "old")
    assert run("git worktree list --porcelain", only).count(b"\nbranch ") == 1  # one checked-out branch
    for checkout_dir in (topic, only):
        marker = run("git branch --list main", checkout_dir).decode().strip()
        assert f"`{marker}`" in guide

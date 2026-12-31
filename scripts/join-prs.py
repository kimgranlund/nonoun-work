#!/usr/bin/env python3
"""Join checked PR heads in an isolated trial worktree, without publishing."""
import argparse
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
from tempfile import NamedTemporaryFile

GENERATED = {
    "codex": re.compile(r"plugins/sdlc/adapters/codex/agents/sdlc-[a-z0-9-]+\.toml"),
    "claude": re.compile(r"plugins/sdlc/agents/[a-z]+(?:-[a-z]+)*-(?:L\d|S|M|L)\.md"),
}


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).rstrip("\n")


def ancestor(root, a, b):
    rc = subprocess.call(["git", "merge-base", "--is-ancestor", a, b], cwd=root)
    if rc not in (0, 1):
        raise ValueError(f"cannot compare {a} and {b}")
    return rc == 0


def heads(root, specs):
    result = {}
    for spec in specs:
        match = re.fullmatch(r"([1-9]\d*)@([0-9a-f]{7,40})", spec)
        if not match:
            raise ValueError(f"expected number@commit, got {spec}")
        number, pin = match.groups()
        ref = f"refs/pull/{number}/head"
        remote = git(root, "ls-remote", "--refs", "origin", ref).split()
        if not remote or not remote[0].startswith(pin):
            raise ValueError(f"#{number} expected {pin}, found {remote[0] if remote else 'no head'}")
        sha = remote[0]
        if number in result or sha in result.values():
            raise ValueError(f"duplicate head #{number}")
        git(root, "fetch", "--quiet", "--no-tags", "--no-write-fetch-head", "--refmap=", "origin", sha)
        if ancestor(root, sha, "refs/heads/main"):
            raise ValueError(f"#{number} already in main")
        result[number] = sha
    return result


def ordered(root, requested):
    left, out = dict(requested), []
    while left:
        first = next(iter(left))
        number = first
        while True:
            parent = next((n for n in left if n != number and ancestor(root, left[n], left[number])), None)
            if parent is None:
                break
            print(f"#{number} contains #{parent}, joining #{parent} first")
            number = parent
        out.append((number, left.pop(number)))
    return out


def conflicts(root):
    return set(git(root, "diff", "--name-only", "--diff-filter=U", "-z").split("\0")) - {""}


def generators(root, files):
    hosts = {host for host, pattern in GENERATED.items() if any(pattern.fullmatch(p) for p in files)}
    if any(not any(pattern.fullmatch(p) for pattern in GENERATED.values()) for p in files):
        raise ValueError("resolve and stage the conflicts, then use --continue: " + ", ".join(sorted(files)))
    for host in sorted(hosts):
        tool = f"plugins/sdlc/scripts/{host}_roles.py"
        subprocess.run([sys.executable, tool, "generate"], cwd=root, check=True)
        folder = "plugins/sdlc/" + ("adapters/codex/agents" if host == "codex" else "agents")
        changed = git(root, "ls-files", "-z", "-m", "-o", "--exclude-standard", "--", folder)
        paths = files | {p for p in changed.split("\0") if GENERATED[host].fullmatch(p)}
        git(root, "add", "-A", "--", *sorted(p for p in paths if GENERATED[host].fullmatch(p)))
    for host in GENERATED:
        subprocess.run([sys.executable, f"plugins/sdlc/scripts/{host}_roles.py", "generate", "--check"],
                       cwd=root, check=True)


def entries(root, move):
    changed = git(root, "diff", "--cached", "--name-only", "-z", "HEAD").split("\0")
    plugin_files = [p for p in changed if p.startswith("plugins/")]
    scripts = sum(p.startswith("scripts/") for p in changed)
    # Repository checks often mention the plugin they check in their entry.
    if scripts > len(plugin_files):
        return
    plugins = {p.split("/")[1] for p in plugin_files}
    other = any(p and not p.startswith(("plugins/", "changelog.d/")) for p in changed)
    homes = {p.parent.name for p in root.glob("plugins/*/CHANGELOG.md")}
    for path in changed:
        src = root / path
        if not re.fullmatch(r"changelog\.d/[^/]+\.md", path) or not src.is_file() or src.is_symlink():
            continue
        text = src.read_text()
        named = {n for n in homes if re.search(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])", text, re.I)}
        choices = (plugins & homes) | named
        if not choices:
            continue
        if other or len(plugins | choices) > 1:
            print(f"{path}: keep in root or move to {', '.join(sorted(choices))}?")
            continue
        dest = Path("plugins") / next(iter(choices)) / path
        if (root / dest).resolve() != root / dest or (root / dest).exists():
            raise ValueError(f"unsafe or occupied destination {dest}")
        print(f"misplaced {path}: mkdir -p {shlex.quote(str(dest.parent))} && "
              + shlex.join(["git", "mv", "--", path, str(dest)]))
        if move:
            (root / dest.parent).mkdir(exist_ok=True)
            git(root, "mv", "--", path, str(dest))


def quick_checks(root):
    signs = ("plugins/sdlc/scripts/loosened.py", "signs", "main", "HEAD")
    docs = ("plugins/sdlc/scripts/docs_check.py", "--root", ".", "--base", "main")
    checks = (
        ("scripts/check-packaging.py",),
        ("scripts/check_spelling.py",),
        docs,
        ("plugins/sdlc/scripts/changelog.py", "check"),
        signs,
    )
    failed = False
    for command in checks:
        result = subprocess.run([sys.executable, *command], cwd=root, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace")
        status = "PASS"
        if result.returncode:
            detail = " ".join(result.stdout.splitlines())
            if command == signs and result.returncode == 1:
                status = f"needs approval: {detail}"
            else:
                failed = True
                status = f"FAIL (exit {result.returncode}) {detail}"
        print("quick", shlex.join(command), status, flush=True)
        if command == docs and not result.returncode:
            for line in result.stdout.splitlines():
                if line.startswith("warning ") or " older warnings" in line:
                    print(line, flush=True)
    if failed:
        raise ValueError("fix the trial and rerun with --continue")


def state_file(root):
    return Path(git(root, "rev-parse", "--absolute-git-dir")) / "join-prs.json"


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(path)


def draft(root, folder, joined):
    rows = []
    for number, sha in joined:
        try:
            title = subprocess.check_output(
                ["gh", "api", "repos/{owner}/{repo}/pulls/" + number, "--jq", ".title"], cwd=root, text=True)
        except (OSError, subprocess.CalledProcessError) as exc:
            raise ValueError(f"cannot read #{number} title with gh, retry with --continue: {exc}") from exc
        tickets = set(re.findall(r"\bT-[0-9]{4,}\b", title))
        if len(tickets) != 1:
            print(f"#{number}: expected one ticket in the PR title, leaving ticket empty")
        rows.append(dict(pr=int(number), head=sha, ticket=tickets.pop() if len(tickets) == 1 else ""))
    # Leave earlier drafts alone, including any decisions added by the maintainer.
    with NamedTemporaryFile("w", dir=folder, prefix="settle-", suffix=".json", delete=False) as output:
        json.dump(rows, output, indent=2)
        output.write("\n")
    print("Settlement draft:", output.name)


def note_missing_entries(root, joined):
    # A PR can merge several earlier heads. Only count paths new to every base.
    earlier = ["refs/heads/main"]
    for number, sha in joined:
        bases = git(root, "merge-base", "--all", sha, *earlier).splitlines()
        additions = []
        for base in bases:
            paths = git(root, "diff", "--name-only", "-z", "--find-renames", "--diff-filter=A", base, sha,
                        "--", ":(glob)changelog.d/*.md", ":(glob)plugins/*/changelog.d/*.md")
            additions.append(set(paths.split("\0")) - {""})
        if not set.intersection(*additions):
            print(f"Note: #{number} brings no changelog entry")
        earlier.append(sha)


def extend(root, trial_dir, path, state, specs):
    if not specs:
        raise ValueError("--add needs reviewed PR heads")
    if state["remaining"] or (path.parent / "MERGE_HEAD").exists():
        raise ValueError("unfinished join, use --continue first")
    head = git(trial_dir, "rev-parse", "HEAD")
    tip = state["tip"]
    if not ancestor(root, tip, head):
        raise ValueError(f"saved tip {tip} is not an ancestor of trial HEAD {head}")
    if git(trial_dir, "status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("trial has unrelated changes")
    if head != tip:
        print("Keeping trial commits:")
        print(git(root, "log", "--reverse", "--format=%H %s", f"{tip}..{head}"))
    requested = heads(root, specs)
    joined = dict(state["joined"])
    for number, sha in requested.items():
        if number in joined or ancestor(root, sha, head):
            raise ValueError(f"#{number} already joined")
    queue = ordered(root, requested)
    main = git(root, "rev-parse", "refs/heads/main")
    if not ancestor(root, main, head):
        print(f"Bringing local main at {main} into the trial first")
        queue.insert(0, (None, main))
    state["tip"] = head
    state["remaining"] = queue
    save(path, state)


def trial(root, name, specs, resume, move, add=False):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", name) or name == "main":
        raise ValueError("choose a new simple trial name")
    trial_dir = root / ".worktrees" / name
    if trial_dir.resolve() != trial_dir:
        raise ValueError("trial path contains a symlink")
    if resume or add:
        if not (trial_dir / ".git").is_file():
            raise ValueError("expected an existing trial")
        if resume and specs:
            raise ValueError("use --continue with the original name only")
        path = state_file(trial_dir)
        state = json.loads(path.read_text())
        if state["path"] != str(trial_dir) or git(trial_dir, "symbolic-ref", "HEAD") != "refs/heads/" + name:
            raise ValueError("trial worktree or branch changed")
        if "base" not in state:
            # Older trials did not save their starting commit.
            state["base"] = git(root, "merge-base", "refs/heads/main", state["tip"])
            print(f"Trial had no saved base. New base {state['base']}. Run the whole batch check first.")
            save(path, state)
        move = move or state["move"]
        if add:
            state["move"] = move
            extend(root, trial_dir, path, state, specs)
        else:
            heads(root, [f"{n}@{s}" for n, s in state["remaining"] if n is not None])
    else:
        if not specs or trial_dir.exists():
            raise ValueError("provide PR heads and an unused trial name")
        queue = ordered(root, heads(root, specs))
        git(root, "worktree", "add", "-b", name, str(trial_dir), "refs/heads/main")
        path = state_file(trial_dir)
        base = git(trial_dir, "rev-parse", "HEAD")
        state = dict(path=str(trial_dir), move=move, remaining=queue, joined=[], base=base, tip=base)
        save(path, state)
    print("Trial:", trial_dir)
    while state["remaining"]:
        number, sha = state["remaining"][0]
        if git(trial_dir, "rev-parse", "HEAD") != state["tip"]:
            raise ValueError("unexpected trial HEAD. Stage the resolution without committing")
        merging = path.parent / "MERGE_HEAD"
        if not merging.exists():
            if git(trial_dir, "status", "--porcelain"):
                raise ValueError("trial has unrelated changes")
            try:
                git(trial_dir, "-c", "merge.autoStash=false", "-c", "rerere.enabled=false",
                    "merge", "--no-commit", "--no-ff", sha)
            except subprocess.CalledProcessError:
                if not conflicts(trial_dir):
                    raise
        label = "main" if number is None else f"#{number}"
        if not merging.exists() or merging.read_text().strip() != sha:
            raise ValueError(f"expected pending merge of {label} at {sha}")
        generators(trial_dir, conflicts(trial_dir))
        entries(trial_dir, move)
        git(trial_dir, "commit", "-m", f"Join {label} at {sha}")
        state["tip"] = git(trial_dir, "rev-parse", "HEAD")
        state["remaining"].pop(0)
        if number is not None:
            state["joined"].append((number, sha))
        save(path, state)
    print("Joined:", " ".join(f"#{n}@{s}" for n, s in state["joined"]))
    note_missing_entries(root, state["joined"])
    quick_checks(trial_dir)
    draft(root, path.parent, state["joined"])
    print("In the trial, export DESIGN_PLAYWRIGHT for the Playwright project and run before landing")
    gate = "python3 plugins/sdlc/scripts/gate_lock.py run --need compute_units=6 --nice --"
    base = state["base"]
    print(f"{gate} python3 scripts/release-check-local.py --changed {base}")
    print("After committing a repair, rerun failed and affected jobs and check design again:")
    print(f"{gate} bash plugins/sdlc/scripts/check.sh --changed {base} --rerun")
    print(f"{gate} bash scripts/check-design.sh --changed {base}")



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("heads", nargs="*")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--add", action="store_true", help="append reviewed heads to a clean, finished trial")
    mode.add_argument("--continue", dest="resume", action="store_true")
    parser.add_argument("--move-entries", action="store_true")
    args = parser.parse_intermixed_args()
    try:
        trial(Path(git(Path.cwd(), "rev-parse", "--show-toplevel")), args.name, args.heads, args.resume,
              args.move_entries, args.add)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"join-prs: {exc}\n")

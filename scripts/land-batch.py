#!/usr/bin/env python3
"""Land a trusted join-prs trial from the maintainer's clean main checkout.

Use Git 2.38 or later for the merge-tree preflight.
Save the successful release-check-local.py --changed output outside the tree.
Run python3 scripts/land-batch.py trial --local LOG --draft DRAFT to preview.
Only after authorization append --go. Repeat with the same inputs to resume.
Keep the trial, its private Git directory and the log through settlement.
After a repair run the long check again and supply the new report.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import signal
import stat
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
join = runpy.run_path(str(HERE / "join-prs.py"))
release = runpy.run_path(str(HERE / "finish-release.py"))
git, ancestor = join["git"], join["ancestor"]
require, refs = release["require"], release["refs"]
MAIN, BACKUP = release["MAIN"], release["BACKUP"]
SDLC = "plugins/sdlc/scripts/"
SHA = r"[0-9a-f]{40}"


def checked_commit(log, base, folder):
    rows = [line for line in log.decode(errors="replace").splitlines() if line.startswith("batch report: ")]
    require(len(rows) == 3, "expected one complete batch report")
    match = re.fullmatch(rf"batch report: commit ({SHA}), base .+ \(({SHA})\)", rows[0])
    require(match and match[2] == base, "wrong long check base")
    jobs = re.fullmatch(r"batch report: selected jobs ok, ([1-9]\d*) jobs, (\d+) taken over, \d+\.\d+s, proof ([a-f0-9]{64})",
                        rows[1])
    require(jobs, "no successful selected jobs")
    require(re.fullmatch(r"batch report: design gate (?:ok, [1-9]\d*|not run \(none selected\), 0) checks, ran whole, \d+\.\d+s",
                         rows[2]), "missing or failed design gate")
    # The log and the trial's private evidence must agree, including the
    # queue before pruning. A count alone cannot show which jobs passed.
    raw = (folder / f"batch-{jobs[3]}.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == jobs[3], "changed batch proof")
    proof = json.loads(raw)
    require(proof["base"] == base and proof["head"] == match[1], "different batch proof")
    require(proof["rows"] == {"selected jobs": rows[1].split(", proof ")[0].removeprefix("batch report: selected jobs "),
                              "design gate": rows[2].removeprefix("batch report: design gate ")}, "different batch report")
    ran, carried = proof["ran"], proof["carried"]
    require(isinstance(ran, list) and isinstance(carried, dict)
            and len(carried) == int(jobs[2]) and len(proof["selected"]) == int(jobs[1])
            and len(set(ran) | set(carried)) == len(ran) + len(carried)
            and proof["selected"] == sorted(ran + list(carried)), "incomplete batch jobs")
    reader = runpy.run_path(str(HERE / "release-check-local.py"))
    plan, direct = reader["batch_run"](folder, proof["run"])
    require(plan["head"] == match[1] and plan["base"] == base
            and sorted(plan["selected"]) == proof["selected"] and set(ran) == direct
            and plan["carried"] == carried, "batch report differs from recorded jobs")
    reader["verify_sources"](folder, plan)
    return match[1]


def git_records(tree, command, *args):
    # Text mode turns CR and CRLF into LF even with Git's NUL delimiters.
    data = subprocess.check_output(["git", command, "-z", *args], cwd=tree)
    require(not data or data.endswith(b"\0"), f"incomplete git {command} output")
    return (os.fsdecode(row) for row in data.split(b"\0") if row)


def clean(tree, branch):
    require(git(tree, "symbolic-ref", "HEAD") == "refs/heads/" + branch, f"expected branch {branch}")
    require(not git(tree, "status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none"),
            f"dirty checkout: {branch}")
    # Status alone can hide edits under assume-unchanged or skip-worktree.
    entries = git_records(tree, "ls-files", "-v")
    require(all(row.startswith("H ") for row in entries), f"hidden index flags: {branch}")
    folder = join["state_file"](tree).parent
    require(not any((folder / name).exists() for name in
                    ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")),
            f"unfinished operation: {branch}")
    return git(tree, "rev-parse", "HEAD")


def remote():
    release["check_origin"]()
    tips = refs("ls-remote", "--refs", "origin", MAIN, BACKUP)
    return tips[MAIN], tips.get(BACKUP, "")


def check_destinations(tree, before, after):
    # Both merge and read-tree can overwrite ignored files. Check every added
    # path, including rename targets and file/directory replacements.
    added = git_records(tree, "diff", "--no-renames", "--ignore-submodules=none", "--name-only",
                        "--no-ext-diff", "--no-textconv", "--diff-filter=A", before, after, "--")
    for name in added:
        path = tree
        for part in Path(name).parts:
            path /= part
            try:
                mode = path.lstat().st_mode
            except FileNotFoundError:
                break
            require(path != tree / name and stat.S_ISDIR(mode),
                    f"occupied destination: {name!r}")


def compare(checked, tip):
    paths = git_records(ROOT, "diff", "--no-renames", "--ignore-submodules=none", "--name-only",
                        "--no-ext-diff", "--no-textconv", checked, tip, "--")
    for path in paths:
        print("since long check:", repr(path))
        require(path.startswith(("docs/work/", "docs/reports/")), "outside allowed folders: " + repr(path))


def dashes(base, tip):
    # Color can prefix the marker. Copy detection and -diff attributes can hide whole files.
    patch = subprocess.check_output(["git", "diff", "--no-color", "--text", "--no-renames", "--no-ext-diff",
                                     "--no-textconv", "-U0", "--output-indicator-new=>", base, tip, "--"])
    for line in patch.split(b"\n"):
        if line.startswith(b">") and any(c.encode() in line for c in "\u2013\u2014"):
            raise ValueError("long dash in added line: " + line[1:].decode(errors="replace"))


def judge(tree, base, tip, env=None):
    # Use raw committed blobs, bypassing checkout filters, symlinks and cached
    # bytecode. Include sibling modules for the judge's transitive imports.
    with tempfile.TemporaryDirectory() as folder:
        for row in git_records(ROOT, "ls-tree", base + ":" + SDLC.rstrip("/")):
            meta, name = row.split("\t", 1)
            if not name.endswith(".py"):
                continue
            mode, kind, oid = meta.split()
            require(kind == "blob" and mode in ("100644", "100755"), f"not a regular judge module: {name}")
            (Path(folder) / name).write_bytes(subprocess.check_output(["git", "cat-file", "blob", oid]))
        result = subprocess.run([sys.executable, "-E", "-S", "-B", str(Path(folder) / "loosened.py"),
                                 "signs", base, tip], cwd=tree, capture_output=True, env=env)
    if result.stderr:
        sys.stderr.buffer.write(result.stderr)
    if result.returncode == 0 and result.stdout == b"no sign\n":
        return []
    # Exit 1 alone could also be a Python exception. Accept only a full sign report.
    lines = result.stdout.decode("utf-8").removesuffix("\n").split("\n")
    require(result.returncode == 1 and not result.stderr and result.stdout.endswith(b"\n")
            and all(re.fullmatch(r"[a-e] .+", line) and line.isprintable() for line in lines),
            "loosened.py failed or returned unexpected output")
    return lines


def validate_approval(approval):
    require(isinstance(approval, dict) and set(approval) == {"text", "signs"}, "invalid approval")
    text, signs = approval["text"], approval["signs"]
    message = '--approved needs "WHO: WHY"'
    require(isinstance(text, str) and text.isprintable(), message)
    who, _, why = text.partition(":")
    require(any(c.isalnum() for c in who) and any(c.isalnum() for c in why), message)
    require(isinstance(signs, list) and signs and all(isinstance(line, str) for line in signs),
            "name each approved line with --sign")


class Batch:
    def __init__(self, args):
        self.args = args
        require(ROOT == Path.cwd() and not git(ROOT, "rev-parse", "--show-prefix"), "run from main checkout root")
        require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", args.name) and args.name != "main",
                "expected a simple trial name")
        self.tree = ROOT / ".worktrees" / args.name
        require(self.tree.resolve() == self.tree and (self.tree / ".git").is_file(), "expected an existing trial")
        path = join["state_file"](self.tree)
        require(path.parent.parent == join["state_file"](ROOT).parent / "worktrees", "foreign trial")
        if args.go:
            self.lock = path.open()
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.inputs = {f: f.read_bytes() for f in (path, args.draft, args.local)}
        state = json.loads(self.inputs[path])
        require(state["path"] == str(self.tree) and state["remaining"] == [] and state["joined"],
                "expected a finished join")
        self.checked = checked_commit(self.inputs[args.local], state["base"], path.parent)
        rows = json.loads(self.inputs[args.draft])
        require([[str(row["pr"]), row["head"]] for row in rows] == state["joined"], "draft differs from join")
        for sha in [state["tip"], *(row["head"] for row in rows)]:
            require(re.fullmatch(SHA, sha) and ancestor(ROOT, sha, self.checked), "long check missing joined head")
        main, tip = self.local()
        require(ancestor(ROOT, state["base"], main) and ancestor(ROOT, state["base"], self.checked)
                and ancestor(ROOT, self.checked, tip),
                "main or trial no longer contains its base")
        self.start = state["base"]
        self.path = path.with_name(f"land-{self.checked}.json")
        self.approval = None
        if self.path.exists():
            saved = json.loads(self.path.read_text())
            self.base, self.before, self.backup = saved["main"], saved["trial"], saved["backup"]
            self.passed = saved["passed"]
            self.approval = saved.get("approval")
            if self.approval is not None:
                validate_approval(self.approval)
            require(saved["joined"] == state["joined"] and saved["checked"] == self.checked
                    and saved["start"] == self.start and re.fullmatch(SHA, self.base)
                    and (self.backup == "" or re.fullmatch(SHA, self.backup)),
                    "different batch in landing record")
            if tip != saved["tip"]:
                # The merge may have finished just before an interruption.
                require(not self.passed and saved["tip"] == self.before and
                        git(ROOT, "show", "-s", "--format=%P", tip) == self.before + " " + self.base,
                        "trial moved since landing started")
        else:
            self.base, self.before = main, tip
            self.backup = refs("show-ref").get("refs/remotes/origin/wip/main", "")
            self.passed = []
            require(not ancestor(ROOT, self.checked, main), "checked batch already in main without landing record")
        if args.approved is not None or args.sign:
            require(args.approved is None or len(args.approved) == 1, "supply --approved only once")
            approval = dict(text=args.approved[0] if args.approved else None, signs=args.sign)
            validate_approval(approval)
            require(self.approval is None or approval == self.approval, "approval differs from landing record")
            self.approval = approval
        self.joined = state["joined"]
        self.tip = tip
        self.checks = {
            "compare with checked commit": lambda: compare(self.checked, self.tip),
            "loosened.py signs from main blobs": self.check_signs,
            "docs_check.py": lambda: self.run(SDLC + "docs_check.py", "--root", ".", "--base", self.base),
            "check_spelling.py": lambda: self.run("scripts/check_spelling.py"),
            "changelog.py check": lambda: self.run(SDLC + "changelog.py", "check"),
            "long dashes": lambda: dashes(self.base, self.tip),
        }
        require(self.passed == list(self.checks)[:len(self.passed)], "invalid landing record")

    def check_signs(self, tip=None, env=None):
        lines = judge(self.tree, self.base, tip or self.tip, env)
        for line in lines:
            print(line)
        if self.approval is None:
            require(not lines, 'loosened checks require --approved "WHO: WHY" and one --sign per line')
        else:
            require(lines == self.approval["signs"], "approval does not match current signs")
            print("loosened checks approved:", self.approval["text"])

    def preview_signs(self, merged):
        # merge-tree writes objects. Keep them private even when the merge fails.
        with tempfile.TemporaryDirectory() as folder:
            objects = git(ROOT, "rev-parse", "--path-format=absolute", "--git-path", "objects")
            # Git accepts a quoted alternate path even when it contains a colon.
            env = dict(os.environ, GIT_OBJECT_DIRECTORY=folder,
                       GIT_ALTERNATE_OBJECT_DIRECTORIES=json.dumps(objects, ensure_ascii=False))
            target = self.tip
            if not merged:
                target = subprocess.check_output(["git", "merge-tree", "--write-tree", self.tip, self.base],
                                                 cwd=self.tree, text=True, env=env).rstrip("\n")
                require(re.fullmatch(SHA, target), "unexpected merge tree")
            self.check_signs(target, env)

    def local(self):
        return clean(ROOT, "main"), clean(self.tree, self.args.name)

    def save(self):
        join["save"](self.path, dict(start=self.start, main=self.base, trial=self.before, backup=self.backup, tip=self.tip,
                                    passed=self.passed, checked=self.checked, joined=self.joined,
                                    approval=self.approval))

    def run(self, *command):
        subprocess.run([sys.executable, "-B", *command], check=True, cwd=self.tree)

    def inspect(self):
        merged = ancestor(ROOT, self.base, self.tip)
        origin, backup = remote()
        main, tip = self.local()
        require(all(path.read_bytes() == data for path, data in self.inputs.items()), "landing inputs changed")
        require(tip == self.tip and (merged or not self.passed), "trial changed")
        ready = merged and len(self.passed) == len(self.checks)
        require(main == self.base or (ready and main == tip), "local main moved")
        require(origin == self.base or (main == tip and origin == tip), "origin/main moved")
        require(backup == self.backup or (origin == tip and backup == tip), "origin/wip/main moved")
        return {
            "long check": True,
            "merge main into trial": merged,
            **{name: name in self.passed for name in self.checks},
            "fast-forward main": main == tip,
            "push main": origin == tip,
            "push wip/main with lease": backup == tip,
            "compare both remote branches": main == origin == backup == tip,
        }

    def fast_forward(self, tree, target):
        trial = "refs/heads/" + self.args.name
        if tree == ROOT:
            branch, before, other, expected = MAIN, self.base, trial, self.tip
        else:
            branch, before, other, expected = trial, self.tip, MAIN, self.base
        require(ancestor(tree, before, target), f"{branch} would not fast-forward")
        # Git children inherit the mask too. Honor a stop after checkout
        # and ref commit (or rollback) agree, before the next step.
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT, signal.SIGTERM})
        try:
            self.checkout(tree, branch, before, target, other, expected)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def verify_remote(self):
        origin, backup = remote()
        require(origin == self.base, "origin/main moved")
        require(backup == self.backup, "origin/wip/main moved")

    def checkout(self, tree, branch, before, target, other, expected):
        # Preparing an update through HEAD locks both HEAD and its referent.
        # Check the branch name under those locks, even if the SHA still matches.
        # EOF before commit aborts the explicit transaction.
        with subprocess.Popen(["git", "update-ref", "--stdin", "-m", "land checked batch"],
                              cwd=tree, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as tx:
            def send(command, expected):
                print(command, file=tx.stdin, flush=True)
                require(tx.stdout.readline().strip() == expected, "failed ref transaction: " + expected)

            send("start", "start: ok")
            send(f"update HEAD {target} {before}\nverify {other} {expected}\nprepare", "prepare: ok")
            require(self.local() == (self.base, self.tip), "main or trial moved before fast-forward")
            check_destinations(tree, before, target)
            # Local locks cannot pin the remote. Check both sides of checkout,
            # then keep the exact leases for changes after the last observation.
            if branch == MAIN:
                self.verify_remote()
            git(tree, "read-tree", "-u", "-m", before, target)
            if branch == MAIN:
                try:
                    self.verify_remote()
                except Exception:
                    # Reverse the checkout while HEAD and both refs are locked.
                    git(tree, "read-tree", "-u", "-m", target, before)
                    raise
            try:
                send("commit", "commit: ok")
            except (OSError, ValueError, KeyboardInterrupt):
                # Wait for the actual ref outcome before reversing our two-tree checkout.
                tx.stdin.close()
                tx.wait()
                if git(tree, "symbolic-ref", "HEAD") == branch and git(tree, "rev-parse", "HEAD") == before:
                    git(tree, "read-tree", "-u", "-m", target, before)
                raise

    def land(self):
        print("checked", self.checked, "trial", self.tip, "main", self.base)
        done = self.inspect()
        first = next((name for name in done if not done[name]), None)
        for name in done:
            print("done" if done[name] else "next" if name == first else "later", name)
        # Check before the first write and again on resume, even after a recorded pass.
        self.preview_signs(done["merge main into trial"])
        if self.args.go and first:
            self.save()
            if not done["merge main into trial"]:
                # Inspect the actual merge result, including directory renames,
                # without first writing files or conflict markers into the trial.
                merged = git(self.tree, "merge-tree", "--write-tree", self.tip, self.base)
                require(re.fullmatch(SHA, merged), "unexpected merge tree")
                target = git(self.tree, "commit-tree", merged, "-p", self.tip, "-p", self.base,
                             "-m", f"Merge main at {self.base} into {self.args.name}")
                require(re.fullmatch(SHA, target), "unexpected merge commit")
                self.fast_forward(self.tree, target)
                self.tip = target
                require(self.inspect()["merge main into trial"], "merge did not bring in main")
                self.save()
            for name, check in self.checks.items():
                if name not in self.passed:
                    print("checking", name, flush=True)
                    require(self.local() == (self.base, self.tip), "main or trial moved during checks")
                    check()
                    require(self.local() == (self.base, self.tip), "main or trial moved during checks")
                    self.passed.append(name)
                    self.save()
            if not self.inspect()["fast-forward main"]:
                self.fast_forward(ROOT, self.tip)
            done = self.inspect()
            require(done["fast-forward main"], "local main did not advance")
            if not done["push main"]:
                # The lease also rejects a rewind to an ancestor after inspection.
                require(ancestor(ROOT, self.base, self.tip), "origin/main would not fast-forward")
                git(ROOT, "push", "--no-follow-tags", "--recurse-submodules=no",
                    "--force-with-lease=" + MAIN + ":" + self.base, "origin", self.tip + ":" + MAIN)
            done = self.inspect()
            require(done["push main"], "main push did not persist")
            if not done["push wip/main with lease"]:
                git(ROOT, "push", "--no-follow-tags", "--recurse-submodules=no",
                    "--force-with-lease=" + BACKUP + ":" + self.backup, "origin", self.tip + ":" + BACKUP)
            require(all(self.inspect().values()), "remote comparison failed")
            print("main and wip/main verified at", self.tip)
        print(shlex.join(["python3", "scripts/settle-prs.py", str(self.args.draft.resolve())]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("name")
    parser.add_argument("--local", type=Path, required=True, help="successful batch report")
    parser.add_argument("--draft", type=Path, required=True, help="settlement draft from join-prs")
    parser.add_argument("--approved", action="append", metavar="WHO: WHY", help="written approval of the named signs")
    parser.add_argument("--sign", action="append", help="exact approved line from the preview, once per line in order")
    parser.add_argument("--go", action="store_true", help="maintainer only: land and push the checked batch")
    os.environ.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1")
    try:
        Batch(parser.parse_args()).land()
    except (ValueError, OSError, TypeError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"land-batch: {exc}\n")

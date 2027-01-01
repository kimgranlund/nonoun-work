#!/usr/bin/env python3
"""Preview a checked release. --go accepts one step or the maintainer's release instruction."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
fill = runpy.run_path(str(HERE / "fill-release-report.py"))
back = runpy.run_path(str(HERE / "read-release-back.py"))
require = fill["require"]
STEPS = {
    "fill": "record the local and Linux results",
    "commit": "commit only the report",
    "tag": "make the annotated tag",
    "main": "integrate the tag into origin/main",
    "push": "publish the tag",
    "backup": "back up main to wip/main with a lease",
    "ci": "check the tag push run",
    "attach": "attach and compare the worksheet and checksum",
    "stable": "fast-forward stable to the peeled tag commit",
    "read-back": "verify and publish the last two rows to main and wip/main",
}
MAIN, BACKUP, STABLE = ("refs/heads/" + name for name in ("main", "wip/main", "stable"))


def git(*args):
    return fill["git"](*args).rstrip("\n")


def refs(command, *args):
    return {name: sha for sha, name in (line.split() for line in git(command, *args).splitlines())}


def check_origin():
    # The report and read-back tools address a fixed repository. Push there too.
    url = git("remote", "get-url", "--all", "origin")
    require(url == git("remote", "get-url", "--push", "--all", "origin") and "\n" not in url,
            "expected one origin for reads and pushes")
    if os.environ.get("GIT_ALLOW_PROTOCOL") == "file" and Path(url).is_dir():
        return  # Disposable offline repository.
    repo = re.escape(fill["REPO"])
    require(re.fullmatch(r"(?:https://github[.]com/|git@github[.]com:|ssh://git@github[.]com/)" +
                         repo + r"(?:\.git)?/?", url), "origin must point to " + fill["REPO"])


def status():
    return git("status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none")


def approvals(version):
    return (f"release {version}", f"yes, release {version}",
            f"Yes, cut {version}", f"Yes, cut {version} (Recommended)")


class Release:
    def __init__(self, args):
        self.report = args.report
        self.run = args.run
        require(Path.cwd().resolve() == HERE.parent and not git("rev-parse", "--show-prefix"),
                "run from the release checkout root")
        require(args.run > 0, "expected a positive dispatch number")
        log = args.local.read_text()
        match = re.search(r", commit ([0-9a-f]{40})$", log.rstrip())
        require(match, "missing release commit in local output")
        self.base = match[1]
        self.local = fill["local"](log, self.base)
        self.repeats = fill["repeat_rows"](log, self.base)
        original = git("show", f"{self.base}:{self.report}") + "\n"
        title = re.match(r"# Release (1\.0\.(?:0|[1-9][0-9]*)) ", original)
        require(title, "expected a prepared release report")
        self.version = title[1]
        self.tag = "v" + self.version
        self.ref = "refs/tags/" + self.tag
        require(re.fullmatch(r"docs/reports/\d{4}-\d\d-\d\d-release-" + self.version.replace(".", "-") + r"\.md",
                             str(self.report)), "report path does not match release")
        self.summary = git("show", "-s", "--format=%s", self.base)
        require(self.summary.startswith(f"release {self.version}: "), "expected the release commit")
        self.names = [s.format(release=self.version) for s in fill["ROWS"]]
        self.pending = self.table(["PENDING"] * len(self.names))
        require(original.count("\n## Verification\n") == 1 and original.endswith(self.pending),
                "expected the prepared Verification table")
        self.before = original[:-len(self.pending)]
        self.wait = args.wait
        self.go = args.go
        if self.go is not None and self.go not in STEPS:
            require(self.go in approvals(self.version), f"expected a step or approval for {self.version}")
        self.all_steps = self.go in approvals(self.version)

    def table(self, results):
        return "\n## Verification\n\n| Check | Result |\n|---|---|\n" + "".join(
            f"| {name} | {value} |\n" for name, value in zip(self.names, results))

    def check_report(self):
        self.head = git("rev-parse", "HEAD")
        self.committed = self.head != self.base
        if self.committed:
            require(git("show", "-s", "--format=%P", self.head) == self.base and
                    git("diff", "--name-only", self.base, self.head) == str(self.report),
                    "expected only the check results commit after the checked release")
        require(not self.report.is_symlink() and self.report.is_file(), "expected a regular report")
        self.current = self.report.read_text()
        self.status = status()
        require(self.status in ("", " M " + str(self.report)), "dirty checkout")
        self.results = self.local + [fill["linux"](self.run, self.head)]
        self.filled = self.current != self.before + self.pending
        prefix = self.before
        for words in approvals(self.version):
            note = f"\n## Maintainer approval\n\n{words}\n"
            if self.current.startswith(prefix + note) or (not self.filled and self.go == words):
                prefix += note
                break
        if self.all_steps:
            require(prefix.endswith("\n" + self.go + "\n"), "approval differs or missing, use one named step")
        if self.filled:
            prefix += fill["repeat_section"](self.current.partition("\n## Verification\n")[0], self.repeats)
        else:
            prefix += fill["draft_repeats"](self.repeats)
        self.checked = prefix + self.table(self.results + ["PENDING"] * 2)
        self.finished = False
        if self.committed:
            require(git("show", f"{self.head}:{self.report}") + "\n" == self.checked,
                    "open or altered row in check results commit")
            if self.current != self.checked:
                values = fill["read_back"]("\n".join(self.current.splitlines()[-2:]), self.names[-2:])
                require(self.current == prefix + self.table(self.results + values), "altered final report")
                self.finished = True
        elif self.filled:
            require(self.current == self.checked, "open or altered check results")

    def check_main(self, pushed, stable):
        """Inspect a newly advertised tip without changing local refs, objects or FETCH_HEAD."""
        self.merge = False
        self.changed_entry = None
        self.published = False
        self.backed_up = self.backup_tip == self.tip
        if self.committed and self.tip == self.head and not stable:
            return True
        parent = git("rev-parse", self.base + "^")
        if self.tip == parent and not pushed:
            return False
        with tempfile.TemporaryDirectory() as scratch:
            git("clone", "-q", "--shared", "--no-checkout", "--no-tags", ".", scratch)
            tracking = "refs/remotes/origin/main"
            git("-C", scratch, "fetch", "-q", "--no-tags", git("remote", "get-url", "origin"),
                "+" + MAIN + ":" + tracking)
            require(git("-C", scratch, "rev-parse", tracking) == self.tip, "origin/main changed during fetch")
            if self.committed:
                ancestor = subprocess.run(["git", "merge-base", "--is-ancestor", self.head, self.tip], cwd=scratch)
                if ancestor.returncode == 0:
                    entry = git("-C", scratch, "ls-tree", self.tip, "--", str(self.report))
                    if entry != git("ls-tree", self.head, "--", str(self.report)):
                        self.changed_entry = entry
                        self.published = self.finished and entry == self.report_entry(self.current)
                    # Later work is outside this release. Only repair an older backup.
                    if stable and not self.backed_up and self.backup_tip:
                        git("-C", scratch, "fetch", "-q", "--no-tags", git("remote", "get-url", "origin"),
                            self.backup_tip)
                        backup = git("-C", scratch, "ls-tree", self.backup_tip, "--", str(self.report))
                        self.backed_up = self.changed_entry is not None and backup == entry
                        if not self.backed_up:
                            ancestor = subprocess.run(["git", "merge-base", "--is-ancestor",
                                                       self.backup_tip, self.tip], cwd=scratch)
                            require(ancestor.returncode == 0, "backup changed, inspect origin/wip/main")
                    return True
                require(ancestor.returncode == 1, "cannot check origin/main history")
            require(not pushed, "origin/main lost the published release")
            runpy.run_path(str(HERE / "prepare-release.py"))["same_as"](Path(scratch), parent)
            self.merge = True
            return False

    def report_entry(self, text, write=False):
        blob = subprocess.check_output(["git", "hash-object", *(["-w"] if write else []), "--stdin"],
                                       input=text, text=True).strip()
        mode = git("ls-tree", self.head, "--", str(self.report)).split()[0]
        return f"{mode} blob {blob}\t{self.report}"

    def publish_report(self, text):
        # Base the single-file commit on the inspected main, keeping HEAD and its index intact.
        self.check_refs()
        require(self.done["stable"] and self.done["push"], "release refs changed during read-back")
        require(self.backup_tip == self.tracked_backup, "backup changed, inspect origin/wip/main")
        git("fetch", "-q", "--no-tags", "--no-write-fetch-head", "--refmap=", "origin", self.tip)
        entry = git("ls-tree", self.tip, "--", str(self.report))
        final = self.report_entry(text, write=True)
        source = self.tip
        if entry != final:
            require(entry == git("ls-tree", self.head, "--", str(self.report)), "report changed on origin/main")
            with tempfile.TemporaryDirectory() as folder:
                env = dict(os.environ, GIT_INDEX_FILE=str(Path(folder) / "index"))
                subprocess.run(["git", "read-tree", self.tip], env=env, check=True)
                subprocess.run(["git", "update-index", "--index-info"], input=final + "\n",
                               text=True, env=env, check=True)
                tree = subprocess.check_output(["git", "write-tree"], env=env, text=True).strip()
            source = git("commit-tree", tree, "-p", self.tip, "-m", f"release {self.version}: read-back")
        if source != self.tip or not self.backed_up:
            check_origin()
            git("push", "--atomic", "--no-follow-tags", "--force-with-lease=" + MAIN + ":" + self.tip,
                "--force-with-lease=" + BACKUP + ":" + self.backup_tip, "origin",
                source + ":" + MAIN, source + ":" + BACKUP)

    def publish_main(self, backup):
        # Import just the inspected tip, never a later value of main. No worktree merge.
        check_origin()
        if self.merge or (backup and self.tip != self.head):
            git("fetch", "-q", "--no-tags", "--no-write-fetch-head", "--refmap=", "origin", self.tip)
        source = self.head
        if backup:
            source = self.tip
        elif self.merge:
            result = subprocess.run(["git", "merge-tree", "--write-tree", self.tip, self.head],
                                    capture_output=True, text=True)
            require(result.returncode == 0, "merge conflict or error: " + result.stdout + result.stderr)
            source = git("commit-tree", result.stdout.strip(), "-p", self.tip, "-p", self.head,
                         "-m", "Merge tag " + self.tag)
        require(refs("ls-remote", "origin", MAIN).get(MAIN) == self.tip, "origin/main changed before push")
        if backup:
            require(self.backup_tip == self.tracked_backup, "backup changed, inspect origin/wip/main")
            git("push", "--no-follow-tags", "--force-with-lease=" + BACKUP + ":" + self.backup_tip,
                "origin", source + ":" + BACKUP)
        else:
            git("push", "--no-follow-tags", "origin", source + ":" + MAIN)

    def check_refs(self):
        check_origin()
        remote = refs("ls-remote", "origin", "refs/tags/v1.0.*", MAIN, BACKUP, STABLE)
        local = refs("show-ref", "--head", "--dereference")
        for name in remote.keys() | local.keys():
            number = re.fullmatch(r"refs/tags/v1\.0\.([0-9]+)", name)
            if number:
                require(int(number[1]) <= int(self.version.split(".")[-1]), "newer tag " + name)
        self.tag_object = local.get(self.ref)
        tagged = self.tag_object is not None
        if tagged:
            require(self.committed and local.get(self.ref + "^{}") == self.head,
                    "local tag is not annotated on the check results commit")
        pushed = self.ref in remote
        if pushed:
            require(tagged and remote[self.ref] == local[self.ref] and remote.get(self.ref + "^{}") == self.head,
                    "remote tag does not match the local annotated tag")
        require(MAIN in remote, "origin/main missing")
        self.tip = remote[MAIN]
        self.backup_tip = remote.get(BACKUP, "")
        self.tracked_backup = local.get("refs/remotes/origin/wip/main", "")
        stable = self.committed and remote.get(STABLE) == self.head
        main = self.check_main(pushed, stable)
        require(not stable or pushed, "stable without the pushed tag")
        require(not self.finished or stable, "final rows before stable")
        self.done = dict(fill=self.filled, commit=self.committed, tag=tagged, main=main, push=pushed,
                         backup=main and self.backed_up,
                         ci=False, attach=False, stable=stable, **{"read-back": self.published})

    def check_assets(self):
        try:
            data = subprocess.check_output(["gh", "release", "view", self.tag, "--json", "assets"],
                                           stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as exc:
            # A missing release is normal until attach. Other errors must stop the run.
            if b"release not found" in exc.stderr.lower():
                return False
            raise
        names = {a["name"] for a in json.loads(data)["assets"]}
        builder = back["BUILDER"]
        if not {builder, builder + ".sha256"} <= names:
            return False
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(["node", str(HERE / "worksheet-bundle.mjs"), "make", self.head, folder],
                           check=True, stdout=subprocess.PIPE)
            for name in (builder, builder + ".sha256"):
                actual = back["gh"]("release", "download", self.tag, "-p", name, "-O", "-")
                require(actual == (Path(folder) / name).read_bytes(), "published file differs: " + name)
        return True

    def inspect(self):
        check_origin()
        self.check_report()
        self.check_refs()
        self.problem = None
        if self.done["push"] and (self.done["backup"] or self.finished):
            try:
                result, detail = back["ci"](self.tag, self.head)
                require(result == "success", f"tag CI {result}: {detail}")
                self.done["ci"] = True
                print("tag CI success:", detail)
            except ValueError as exc:
                self.problem = str(exc)
            if self.done["ci"]:
                self.done["attach"] = self.check_assets()
        if self.finished and not self.problem:
            require(self.done["attach"] and self.current == self.read_back(),
                    "final report differs from published release")
        if self.changed_entry is not None and not self.published:
            # The atomic push can succeed before the local copy is written.
            require(self.done["stable"] and not self.finished and
                    self.changed_entry == self.report_entry(self.read_back()), "report changed on origin/main")
        for step, action in STEPS.items():
            state = "done" if self.done[step] else "next" if step == self.next_step() else "later"
            if step == "main" and self.merge:
                action = f"merge {self.tag} into origin/main at {self.tip}"
            print(f"{state} {step}: {action}")
        if self.problem:
            # read-release-back distinguishes absent and unfinished runs from terminal failures.
            if self.problem.startswith("no release-check run for tag ") or (
                    self.problem.startswith("[run ") and f" for {self.tag} still " in self.problem):
                if self.wait:
                    print(self.problem, "checking again in 15 seconds", flush=True)
                    time.sleep(15)
                    return False
                self.problem += "\nResume: " + shlex.join(["python3", *sys.argv, "--wait"])
            raise ValueError(self.problem)
        return True

    def next_step(self):
        return next((step for step in STEPS if not self.done[step]), None)

    def read_back(self):
        output = subprocess.check_output([sys.executable, "-B", str(HERE / "read-release-back.py"), self.tag],
                                         text=True)
        values = fill["read_back"](output, self.names[-2:])
        print(output, end="")
        return self.checked.replace(self.table(self.results + ["PENDING"] * 2), self.table(self.results + values))

    def check_checkout(self):
        require(git("rev-parse", "HEAD") == self.head and self.report.read_text() == self.current and
                status() == self.status, "checkout changed during verification")

    def execute(self, step):
        text = None
        if step == "read-back":
            text = self.read_back()
        elif step == "fill":
            text = self.checked
        self.check_checkout()
        if step == "read-back":
            self.publish_report(text)
            self.check_checkout()
        if text:
            if text == self.current:
                return
            with tempfile.NamedTemporaryFile(mode="w", dir=self.report.parent, delete=False) as out:
                out.write(text)
            os.chmod(out.name, self.report.stat().st_mode)
            os.replace(out.name, self.report)
        elif step == "commit":
            git("commit", "-m", f"release {self.version}: check results", "--only", "--", str(self.report))
        elif step == "tag":
            require(not self.status, "dirty checkout before tag")
            git("tag", "-a", self.tag, "-m", self.summary, self.head)
        elif step in ("main", "backup"):
            self.publish_main(step == "backup")
        elif step == "attach":
            output = subprocess.check_output(["node", str(HERE / "worksheet-bundle.mjs"), "attach", self.tag],
                                             text=True)
            require(re.search(r"the downloaded copy matches [0-9a-f]{64}$", output), "worksheet comparison missing")
            print(output, end="")
        else:
            if step == "stable":
                # Downloads can take time. Check the live refs again before the push.
                self.check_refs()
                require(all(self.done[k] for k in ("main", "push", "backup")) and not self.done["stable"],
                        "release refs changed during verification")
            check_origin()
            target = {"push": self.ref, "stable": STABLE}[step]
            source = self.tag_object if step == "push" else self.head
            git("push", "--no-follow-tags", "origin", source + ":" + target)

    def finish(self):
        print(self.tag, self.base, self.summary)
        attempted = set()
        while True:
            if not self.inspect():
                continue
            step = self.next_step()
            if self.go is None or not step or self.done.get(self.go):
                return
            require(self.all_steps or step == self.go, f"next step is {step}")
            key = (step, self.tip if step == "backup" else None)
            require(key not in attempted, f"{step} did not persist, inspect before retrying")
            attempted.add(key)
            self.execute(step)
            if not self.all_steps:
                return


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("report", type=Path)
    parser.add_argument("--local", required=True, type=Path)
    parser.add_argument("--run", required=True, type=int, help="Linux dispatch number")
    parser.add_argument("--wait", action="store_true", help="poll for the tag push run until it completes")
    parser.add_argument("--go", action="append", help=", ".join(STEPS) + " or 'release 1.0.N'")
    args = parser.parse_args()
    if args.go:
        if len(args.go) != 1:
            parser.error("give --go once")
        args.go = args.go[0]
    os.environ.update(GIT_OPTIONAL_LOCKS="0", GH_REPO=fill["REPO"], GH_HOST="github.com", GIT_NO_REPLACE_OBJECTS="1")
    try:
        Release(args).finish()
    except (ValueError, OSError, TypeError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"finish-release: {exc}\n")

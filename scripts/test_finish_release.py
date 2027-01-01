"""Exercise the release tools in a disposable checkout with a bare origin and fake gh."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
NAMES = runpy.run_path(str(HERE / "prepare-release.py"))["CHECKS"]
TAG = "v1.0.99"
WORDS = "yes, release 1.0.99"
REPORT = "docs/reports/2026-12-31-release-1-0-99.md"
GH = r'''
import json, os, shutil, subprocess, sys
from pathlib import Path

root = Path(os.environ["FAKE"])
args = sys.argv[1:]
def git(*args):
    return subprocess.check_output(["git", "--git-dir", str(root/"remote"), *args])

if args[0] == "release":
    verb, tag = args[1:3]
    folder = root/tag
    if verb == "create":
        assert "--verify-tag" in args
        folder.mkdir()
    elif not folder.exists():
        sys.exit("release not found")
    elif verb == "view":
        print(json.dumps(dict(assets=[dict(name=p.name) for p in folder.iterdir()])))
    elif verb == "upload":
        for file in args[3:]:
            assert not (folder/Path(file).name).exists()
            shutil.copy(file, folder)
    elif verb == "download":
        if "--dir" in args:
            for i, flag in enumerate(args):
                if flag == "--pattern":
                    shutil.copy(folder/args[i+1], args[args.index("--dir")+1])
        else:
            if (root/"advance").exists():
                git("update-ref", "refs/tags/v1.0.100", tag+"^{commit}")
            sys.stdout.buffer.write((folder/args[args.index("-p")+1]).read_bytes())
    else:
        sys.exit(2)
    sys.exit()

assert args[0] == "api"
path = next(a for a in args if a.startswith("repos/")).split("/",3)[3]
if path == "actions/runs/42":
    print((root/"linux").read_text())
    sys.exit()
tag = "v1.0.99"
head = git("rev-parse", tag+"^{commit}").decode().strip()
if path.startswith("actions/workflows/release-check.yml/runs?"):
    assert path.endswith("event=push&head_sha="+head)
    run = dict(id=43, html_url="https://github.com/kimgranlund/nonoun-work/actions/runs/43",
               path=".github/workflows/release-check.yml", event="push", head_branch=tag,
               head_sha=head, status="completed", conclusion="success",
               run_started_at="2026-12-31T00:00:00Z", updated_at="2026-12-31T00:02:00Z")
    run.update(json.loads((root/"ci").read_text()))
    data = dict(workflow_runs=[] if run.pop("missing", False) else [run])
    if "then" in run:
        (root/"ci").write_text(json.dumps(run["then"]))
elif path == "commits/refs%2Ftags%2F"+tag:
    data = dict(sha=head)
elif path.startswith("git/matching-refs/"):
    data = [dict(ref="refs/"+name, object=dict(sha=git("rev-parse", name).decode().strip()))
            for name in ("heads/stable", "tags/"+tag) if name.startswith(path[18:])]
elif path == "git/trees/"+head+"?recursive=1":
    data = dict(truncated=False, tree=[dict(type="blob", path=line.split("\t")[1], sha=line.split()[2])
                for line in git("ls-tree","-r",head).decode().splitlines()])
elif path.startswith("git/blobs/"):
    sys.stdout.buffer.write(git("cat-file","blob",path.split("/")[-1]))
    sys.exit()
else:
    sys.exit(path)
print(json.dumps(data))
'''


class Finish(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, env=self.env, text=True).strip()

    def commit(self, message):
        self.git("add", ".")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.env = dict(PATH=str(self.root) + os.pathsep + os.environ["PATH"], HOME=str(self.root),
                        FAKE=str(self.root), GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file")
        gh = self.root / "gh"
        gh.write_text("#!" + sys.executable + "\n" + GH)
        gh.chmod(0o755)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("init", "-q", "--bare", str(self.root / "remote"))
        self.git("remote", "add", "origin", str(self.root / "remote"))
        for name in ("scripts/prepare-release.py", "plugins/sdlc/scripts/plugin_min.py", "plugins/sdlc/scripts/roots.py",
                     "scripts/finish-release.py", "scripts/fill-release-report.py", "scripts/read-release-back.py",
                     "scripts/worksheet-bundle.mjs", "plugins/sdlc/scripts/iso_dates.py",
                     "plugins/design/skills/fill-worksheet"):
            target = self.repo / name
            target.parent.mkdir(parents=True, exist_ok=True)
            source = HERE.parent / name
            (shutil.copytree if source.is_dir() else shutil.copy)(source, target)
        for name in ("sdlc", "design"):
            for host in ("claude", "codex"):
                manifest = self.repo / f"plugins/{name}/.{host}-plugin/plugin.json"
                manifest.parent.mkdir(parents=True)
                manifest.write_text(json.dumps(dict(name=name, version="1.0.0")))
        for name in (".claude-plugin", ".agents/plugins"):
            folder = self.repo / name
            folder.mkdir(parents=True)
            (folder / "marketplace.json").write_text('{"plugins":[{"name":"design"},{"name":"sdlc"}]}')
        self.base = self.commit("Linux")
        self.git("push", "-q", "origin", "main")
        self.linux(self.base)
        self.ci()
        self.report = self.repo / REPORT
        self.report.parent.mkdir(parents=True)
        self.report.write_text("# Release 1.0.99 (date)\n\nMarketplace release: `design` 1.0.0, `sdlc` 1.0.0.\n"
                               "\n## Verification\n\n| Check | Result |\n|---|---|\n" + "".join(
                                   f"| {name.format(release='1.0.99')} | PENDING |\n" for name in NAMES))
        self.prepare()

    def prepare(self):
        self.head = self.commit("release 1.0.99: fixture")
        (self.root / "local").write_text("".join(f"release report: {s}, 12s, commit {self.head}\n" for s in (
            "full check ok, 165 jobs, tier full", "design gate ok, 43 checks",
            "browser suite ok, 27 checks, 9 ran, 18 reused")))

    def linux(self, sha):
        (self.root / "linux").write_text(json.dumps(dict(id=42, head_sha=sha, event="workflow_dispatch",
            head_branch="main", path=".github/workflows/release-check.yml", status="completed", conclusion="success")))

    def ci(self, **kw):
        (self.root / "ci").write_text(json.dumps(kw))

    def snapshot(self):
        return (self.git("show-ref"), self.git("ls-remote", "origin"), self.git("status", "--porcelain"),
                self.report.read_bytes(), {p.name: p.read_bytes() for p in (self.root / TAG).glob("*")})

    def call(self, step=None, error=None, wait=False):
        before = self.snapshot()
        cmd = [sys.executable, "-B", "scripts/finish-release.py", REPORT, "--local", "../local", "--run", "42"]
        if step:
            cmd += ["--go", step]
        if wait:
            cmd.append("--wait")
        result = subprocess.run(cmd, cwd=self.repo, env=self.env, text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, int(bool(error)), result.stderr + result.stdout)
        if error:
            self.assertIn(error, result.stderr)
        if not step:
            self.assertEqual(before, self.snapshot())
        return result.stderr if error else result.stdout

    def published(self, parent):
        tip = self.git("rev-parse", "origin/main")
        self.assertEqual(self.git("rev-parse", "origin/wip/main"), tip)
        for branch in ("main", "wip/main"):
            self.assertEqual(self.git("ls-remote", "origin", "refs/heads/" + branch).split()[0], tip)
        self.assertEqual(self.git("show", "-s", "--format=%P", tip), parent)
        self.assertEqual(self.git("diff", "--name-only", parent, tip), REPORT)
        self.assertEqual(self.git("show", tip + ":" + REPORT) + "\n", self.report.read_text())
        self.assertNotIn("PENDING", self.report.read_text())

    def test_wait(self):
        self.ci(missing=True)
        error = self.call(WORDS, "no release-check run")
        self.assertIn(f"Resume: python3 scripts/finish-release.py {REPORT} --local ../local --run 42 "
                      f"--go '{WORDS}' --wait", error)
        # Skip real sleeps in this disposable checkout.
        (self.root / "sitecustomize.py").write_text("import time\ntime.sleep = lambda seconds: None\n")
        self.env["PYTHONPATH"] = str(self.root)
        self.ci(missing=True, then=dict(status="queued", then=dict(status="in_progress", then={})))
        output = self.call(WORDS, wait=True)
        for message in ("no release-check run", "still queued", "still in_progress", "tag CI success"):
            self.assertIn(message, output)
        self.published(self.git("rev-parse", TAG + "^{commit}"))
        before = self.snapshot()
        self.call(WORDS, wait=True)
        self.assertEqual(before, self.snapshot())

    def test_repeat_after_landing(self):
        self.call(WORDS)
        original = self.git("rev-parse", "origin/wip/main")
        landed = self.land("scripts/later.py", "pass")
        before = self.snapshot()
        self.call(WORDS)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(self.git("rev-parse", "origin/wip/main"), original)

        # Resume after the remote push but before saving the local report.
        self.git("restore", REPORT)
        self.call(WORDS)
        self.assertEqual(before, self.snapshot())

        # A backup that lacks the final rows still needs repair.
        self.git("--git-dir", str(self.root / "remote"), "update-ref", "refs/heads/wip/main", TAG + "^{commit}")
        self.git("fetch", "-q", "origin")
        self.call(WORDS)
        self.assertEqual(self.git("rev-parse", "origin/wip/main"), landed)
        self.assertEqual(self.git("rev-parse", "origin/main"), landed)

    def test_repeat_report_conflict(self):
        self.call(WORDS)
        self.land(REPORT, "another writer")
        before = self.snapshot()
        self.call(WORDS, "report changed on origin/main")
        self.assertEqual(before, self.snapshot())

    def test_repeat_backup_conflict(self):
        self.call(WORDS)
        self.report.write_text("other backup")
        self.commit("backup")
        self.git("push", "-q", "origin", "HEAD:wip/main", "--force")
        self.git("reset", "--hard", TAG)
        self.report.write_text(self.git("show", "origin/main:" + REPORT) + "\n")
        before = self.snapshot()
        self.call(WORDS, "backup changed")
        self.assertEqual(before, self.snapshot())

    def test_red_wait(self):
        self.ci(conclusion="failure")
        error = self.call(WORDS, "tag CI failure", wait=True)
        self.assertIn("https://github.com/kimgranlund/nonoun-work/actions/runs/43", error)
        self.assertNotIn("Resume:", error)
        self.assertFalse((self.root / TAG).exists())
        self.assertFalse(self.git("ls-remote", "origin", "refs/heads/stable"))

    def test_report_conflict(self):
        for step in ("fill", "commit", "tag", "main", "push", "backup", "attach", "stable"):
            self.call(step)
        self.land(REPORT, "another writer")
        before = self.snapshot()
        self.call("backup", "report changed on origin/main")
        self.call("read-back", "report changed on origin/main")
        self.assertEqual(self.snapshot(), before)

    def test_stop_after_each_step(self):
        steps = "fill commit tag main push backup ci attach stable read-back".split()
        for step in steps:
            plan = self.call()
            for name in steps:
                self.assertIn(" " + name + ": ", plan)
            self.assertIn(("done " if step == "ci" else "next ") + step + ":", plan)
            self.call(step)
            after = self.snapshot()
            self.call(step)
            self.assertEqual(self.snapshot(), after)
        self.assertEqual(self.call().count("done "), len(steps))
        tag = self.git("rev-parse", TAG + "^{commit}")
        self.published(tag)
        self.assertEqual(self.git("rev-parse", "origin/stable"), tag)
        self.assertNotIn("PENDING", self.report.read_text())
        self.assertEqual(self.git("show", TAG + ":" + REPORT).count("PENDING"), 2)

    def test_repeat_before_commit(self):
        log = self.root / "local"
        attempts = [dict(rc=i, time=f"2026-12-31T12:00:0{1-i}.000000+00:00", seconds=3) for i in (1, 0)]
        log.write_text(f"release repeat: example {json.dumps(attempts)}, commit {self.head}\n" + log.read_text())
        self.call(WORDS, "cause and ticket")
        draft = self.report.read_text()
        self.assertIn("Cause: PENDING | Ticket: PENDING", draft)
        before = self.snapshot()
        self.call("commit", "cause and ticket")
        self.assertEqual(self.snapshot(), before)
        complete = draft.replace("Cause: PENDING | Ticket: PENDING", "Cause: clock skew | Ticket: #42")
        self.report.write_text(complete.replace("exit 1", "exit 2"))
        self.call("commit", "altered repeat evidence")
        self.report.write_text(complete)
        self.call(WORDS)
        self.assertIn("Cause: clock skew | Ticket: #42", self.report.read_text())
        self.assertNotIn("PENDING", self.report.read_text())

    def test_approval(self):
        before = self.snapshot()
        for words in ("Yes, cut 1.0.98", "Yes, cut 1.0.99 (recommended)", "yes, release 1.0.990", "do not release 1.0.99", "yes", "release 1.0.98"):
            self.call(words, "approval for")
        self.call("tag", "next step is fill")
        self.assertEqual(before, self.snapshot())
        self.ci(status="queued")
        self.call(WORDS, "queued")
        self.assertEqual(self.report.read_text().count(WORDS), 1)
        self.assertFalse(self.git("ls-remote", "origin", "refs/heads/stable"))
        self.ci()
        self.call(WORDS)
        self.assertNotIn("PENDING", self.report.read_text())
        self.assertEqual(self.report.read_text().count(WORDS), 1)

        valid = self.report.read_text()
        for fake in (valid.replace("4 manifests", "6 manifests").replace("2 plugins", "3 plugins"),
                     valid.replace("run 43", "run 444").replace("runs/43", "runs/444")):
            self.assertNotEqual(fake, valid)
            self.report.write_text(fake)
            self.call("read-back", "final report differs")
            self.assertEqual(self.report.read_text(), fake)

    def land(self, path, text):
        other = self.root / "other"
        if not other.exists():
            self.git("clone", "-q", "-b", "main", str(self.root / "remote"), str(other))
        target = other / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        self.git("-C", str(other), "add", ".")
        self.git("-C", str(other), "-c", "user.name=test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "landing")
        self.git("-C", str(other), "push", "-q", "origin", "main")
        return self.git("-C", str(other), "rev-parse", "HEAD")

    def tagged(self):
        for step in ("fill", "commit", "tag"):
            self.call(step)
        return self.git("rev-parse", TAG + "^{commit}")

    def test_ticket_before_push(self):
        tag = self.tagged()
        record = self.land("docs/work/1234-new/handoff.md", "ticket")
        self.assertIn("next main", self.call())
        self.call("main")
        self.call("main")
        self.git("fetch", "-q", "origin")
        self.assertEqual(self.git("show", "-s", "--format=%P", "origin/main"), record + " " + tag)
        for step in ("push", "backup"):
            self.call(step)
        self.assertEqual(self.git("rev-parse", "origin/wip/main"), self.git("rev-parse", "origin/main"))
        self.assertEqual(self.git("rev-parse", "HEAD"), tag)
        for step in ("attach", "stable", "read-back"):
            self.call(step)
        self.assertEqual(self.git("rev-parse", "origin/stable"), tag)
        self.assertNotIn("PENDING", self.report.read_text())

    def test_code_before_push(self):
        self.tagged()
        self.land("scripts/change.py", "pass")
        before = self.snapshot()
        self.call("main", "scripts/change.py")
        self.call("main", "scripts/change.py")
        self.assertEqual(before, self.snapshot())

    def test_reverted_code_before_push(self):
        self.tagged()
        self.land("scripts/change.py", "pass")
        other = str(self.root / "other")
        self.git("-C", other, "-c", "user.name=test", "-c", "user.email=test@example.invalid",
                 "revert", "--no-edit", "HEAD")
        self.git("-C", other, "push", "-q", "origin", "main")
        self.call("main", "scripts/change.py")

    def test_stale_backup(self):
        self.tagged()
        self.call("main")
        self.call("push")
        self.git("--git-dir", str(self.root / "remote"), "update-ref", "refs/heads/wip/main", self.base)
        before = self.snapshot()
        self.call("backup", "backup changed")
        self.assertEqual(before, self.snapshot())

    def test_conflict(self):
        (self.repo / "docs/work").mkdir()
        (self.repo / "docs/work/NOTES.md").write_text("release")
        self.git("reset", "--soft", self.base)
        self.prepare()
        self.tagged()
        self.land("docs/work/NOTES.md", "other")
        before = self.snapshot()
        self.call("main", "conflict")
        self.assertEqual(before, self.snapshot())

    def test_landing_during_ci(self):
        words = "Yes, cut 1.0.99 (Recommended)"
        self.ci(status="queued")
        self.call(words, "queued")
        tag = self.git("rev-parse", TAG + "^{commit}")
        landed = self.land("scripts/change.py", "pass")
        self.assertIn("next backup", self.call())
        self.ci()
        self.call(words)
        self.call(words)
        self.published(landed)
        self.assertEqual(self.git("show", "origin/main:scripts/change.py"), "pass")
        self.assertEqual(self.git("rev-parse", "origin/stable"), tag)
        self.assertEqual(self.report.read_text().count(words), 1)

    def test_cut(self):
        words = "Yes, cut 1.0.99"
        self.ci(status="queued")
        self.call(words, "queued")
        self.assertEqual(self.report.read_text().count(words), 1)

    def test_tag_refusals(self):
        self.call("fill")
        self.call("commit")
        (self.repo / "extra").touch()
        self.call("tag", "dirty")
        (self.repo / "extra").unlink()
        self.linux(self.git("commit-tree", "HEAD^{tree}", "-m", "unrelated"))
        self.call("tag", "outside the release ancestry")
        self.linux(self.base)
        self.report.write_text(self.report.read_text().replace("PASS", "PENDING"))
        self.git("commit", "--amend", "-qam", "open row")
        self.call("tag", "open or altered")
        self.assertFalse(self.git("tag"))

    def test_push_destination(self):
        self.git("remote", "set-url", "--push", "origin", str(self.root / "other"))
        self.call("fill", "one origin")
        self.assertFalse(self.git("status", "--porcelain"))

    def test_changed_code(self):
        (self.repo / "scripts/extra.py").write_text("pass")
        self.prepare()
        self.call("tag", "changed since Linux")
        self.assertFalse(self.git("tag"))

    def test_stable_refusals(self):
        for step in ("fill", "commit", "tag", "main", "push", "backup", "attach"):
            self.call(step)
        self.ci(conclusion="failure")
        self.call("stable", "tag CI failure")
        self.ci(head_sha=self.base)
        self.call("stable", "no release-check run")
        self.ci()
        builder = self.root / TAG / "fill-worksheet.mjs"
        original = builder.read_bytes()
        builder.write_text("different")
        self.call("stable", "published file differs")
        builder.write_bytes(original)
        (self.root / "advance").touch()
        self.call("stable", "newer tag")
        self.call("stable", "newer tag")
        self.assertFalse(self.git("ls-remote", "origin", "refs/heads/stable"))


if __name__ == "__main__":
    unittest.main()

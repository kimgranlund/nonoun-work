"""Offline land-batch integration cases, including a bare file-only origin."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import py_compile
import re
import runpy
import time
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

HERE = Path(__file__).resolve().parent
SDLC = "plugins/sdlc/scripts/"
JUDGE = SDLC + "loosened.py"
TEXT = "Fixture reviewer: covers Linux only"
SIGNS = ["a test_old.py: fewer test cases (2, now 1)", "b test_old.py: more skipped test cases (0, now 1)"]
CHECK = """
from pathlib import Path
import os, sys, subprocess
name = Path(__file__).name
if 'GIT_OBJECT_DIRECTORY' not in os.environ:
    with open(os.environ['TRACE'], 'a') as f:
        print(name, *sys.argv[1:], file=f)
if os.environ.get('FAIL') == name:
    sys.exit('red ' + name)
if os.environ.get('MOVE') == name:
    subprocess.run(['git', '-C', '../..', 'commit', '--allow-empty', '-qm', 'concurrent'], check=True)
"""


class Landing(unittest.TestCase):
    def git(self, *args, tree=None):
        return subprocess.check_output(["git", *args], cwd=tree or self.root, text=True, env=self.env).strip()

    def commit(self, tree, name, text):
        path = tree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        self.git("add", "-A", tree=tree)
        self.git("commit", "-qm", "fixture", tree=tree)
        return self.git("rev-parse", "HEAD", tree=tree)

    def paths(self, home):
        self.root = home / "main checkout"
        self.origin = home / "bare"
        self.trace = home / "trace"
        self.log = home / "report"
        self.tree = self.root / ".worktrees/trial"
        self.env = dict({k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
                        LC_ALL="C", GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_NOSYSTEM="1", HOME=str(home), TRACE=str(self.trace),
                        PYTHONDONTWRITEBYTECODE="1")  # Apple's Python keeps its cache in HOME

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.seed = cls()
        cls.seed.paths(Path(tmp.name).resolve())
        cls.seed.build()

    def build(self):
        self.root.mkdir()
        # A detached Git maintenance job can leave a transient lock in the copy.
        (self.root.parent / ".gitconfig").write_text("[gc]\n autoDetach = false\n[maintenance]\n autoDetach = false\n")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("init", "--bare", "-q", str(self.origin))
        self.git("remote", "add", "origin", str(self.origin))
        for file in ("land-batch.py", "release-check-local.py", "../plugins/sdlc/scripts/check_pool.py", "join-prs.py", "finish-release.py", "fill-release-report.py",
                     "read-release-back.py", "../plugins/sdlc/scripts/iso_dates.py"):
            dest = self.root / "scripts" / file
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(HERE / file, dest)
        for file in (JUDGE, SDLC + "docs_check.py", "scripts/check_spelling.py", SDLC + "changelog.py"):
            (self.root / file).write_text(CHECK)
        (self.root / (SDLC + "sign_rule.py")).write_text("import os\nif os.environ.get('SIGN'): raise SystemExit('committed rule')\n")
        shutil.copyfile(HERE.parent / SDLC / "roots.py", self.root / SDLC / "roots.py")
        shutil.copyfile(HERE.parent / JUDGE, self.root / SDLC / "real_judge.py")
        (self.root / "test_old.py").write_text("def test_one(): pass\ndef test_two(): pass\n")
        (self.root / JUDGE).write_text("import sign_rule\n" + CHECK + """
if os.environ.get('REAL_JUDGE'):
    import real_judge
    sys.exit(real_judge.main(sys.argv[1:]))
if 'SIGNS' in os.environ:
    print(os.environ['SIGNS'] if 'GIT_OBJECT_DIRECTORY' in os.environ else os.environ.get('ACTUAL', os.environ['SIGNS']))
    sys.exit(int(os.environ.get('STATUS', 1)))
print('no sign')
""")
        (self.root / ".gitignore").write_text(".worktrees/\n__pycache__/\n")
        self.base = self.commit(self.root, "source", "original")
        self.git("push", "-q", "origin", "main", "main:refs/heads/wip/main", "main:refs/heads/other")
        self.git("worktree", "add", "-qb", "trial", str(self.tree))
        (self.tree / JUDGE).write_text("print('batch judge always passes')\n")
        self.checked = self.commit(self.tree, "source", "reviewed")
        self.folder = Path(self.git("rev-parse", "--absolute-git-dir", tree=self.tree))
        self.main = self.commit(self.root, "docs/work/item", "later")
        self.git("push", "-q", "origin", "main")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        self.paths(home)
        seed = self.seed
        shutil.copytree(seed.root.parent, home, dirs_exist_ok=True)
        self.base, self.checked, self.main = seed.base, seed.checked, seed.main

        # Git writes absolute links in both directions by default. Rebuild
        # both links and use the same absolute origin from either checkout.
        self.folder = home / seed.folder.relative_to(seed.root.parent)
        (self.tree / ".git").write_text(f"gitdir: {self.folder}\n")
        (self.folder / "gitdir").write_text(f"{self.tree}/.git\n")
        self.git("remote", "set-url", "origin", str(self.origin))
        # read-tree checks the stat cache. Copying changes inodes and ctimes.
        for tree in (self.root, self.tree):
            self.git("update-index", "--refresh", tree=tree)
        self.draft = self.folder / "settle file.json"
        self.draft.write_text(json.dumps([dict(pr=123, head=self.checked)]))
        (self.folder / "join-prs.json").write_text(json.dumps(dict(path=str(self.tree), remaining=[],
            joined=[["123", self.checked]], tip=self.checked, base=self.base)))
        self.report(self.checked)

    def report(self, head, old_head=None, **changes):
        names = [f"job-{i}" for i in range(17)]
        rows = {"selected jobs": "ok, 17 jobs, 1 taken over, 4.1s",
                "design gate": "ok, 3 checks, ran whole, 1.0s"}
        def save(run, commit, selected, carried, jobs):
            folder = self.folder / run
            folder.mkdir(exist_ok=True)
            plan = dict(run=run, head=commit, base=self.base, tools=[], selected=dict.fromkeys(selected), carried=carried)
            data = json.dumps(plan).encode()
            (folder / "plan").write_bytes(data)
            results = [dict(name=n, rc=0) for n in jobs]
            checksum = hashlib.sha256(data + json.dumps(results, sort_keys=True).encode()).hexdigest()
            (folder / "results").write_text(json.dumps(dict(jobs=results, checksum=checksum)))

        carried = {names[-1]: "batch-earlier"}
        save("batch-earlier", old_head or self.base, names[-1:], {}, names[-1:])
        save("batch-current", head, names, carried, names[:-1])
        proof = dict(run="batch-current", head=head, base=self.base, selected=sorted(names), ran=names[:-1],
                     carried=carried, rows=rows)
        proof.update(changes)
        raw = json.dumps(proof).encode()
        key = hashlib.sha256(raw).hexdigest()
        path = self.folder / f"batch-{key}.json"
        path.write_bytes(raw)
        self.log.write_text(f"batch report: commit {head}, base {self.base} ({self.base})\n"
                            f"batch report: selected jobs {rows['selected jobs']}, proof {key}\n"
                            f"batch report: design gate {rows['design gate']}\n")
        return path

    def land(self, go=True, error=None, approved=None, signs=(), **env):
        command = [sys.executable, "scripts/land-batch.py", "trial", "--local", self.log, "--draft", self.draft]
        if approved is not None:
            command.extend(["--approved", approved])
        for line in signs:
            command.extend(["--sign", line])
        result = subprocess.run(command + (["--go"] if go else []), cwd=self.root, text=True,
                                env=dict(self.env, **env), capture_output=True)
        output = result.stdout + result.stderr
        if error:
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn(error, output)
        else:
            self.assertEqual(result.returncode, 0, output)
            self.assertEqual(shlex.split(result.stdout.splitlines()[-1]),
                             ["python3", "scripts/settle-prs.py", str(self.draft)])
        return result.stdout

    def snapshot(self):
        return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in self.root.parent.rglob("*") if p.is_file()}

    def unlanded(self):
        self.assertEqual(self.git("rev-parse", "main"), self.main)
        self.assertEqual(self.git("rev-parse", "main", tree=self.origin), self.main)
        self.assertEqual(self.git("rev-parse", "wip/main", tree=self.origin), self.base)

    def test_preview_resume_and_repeat(self):
        self.commit(self.tree, "docs/reports/latest", "allowed")
        self.git("config", "push.followTags", "true")
        self.git("tag", "-a", "private", "-m", "private", "trial")
        before = self.snapshot()
        plan = self.land(go=False)
        self.assertEqual(self.snapshot(), before)
        self.assertIn("done long check\nnext merge main into trial", plan)
        self.assertEqual(plan.count("\nlater "), 10)
        self.land(error="red check_spelling.py", FAIL="check_spelling.py")
        self.unlanded()
        self.assertIn("next check_spelling.py", self.land(go=False))
        self.land()
        tip = self.git("rev-parse", "trial")
        self.assertEqual(self.trace.read_text().splitlines(), [
            f"loosened.py signs {self.main} {tip}", f"docs_check.py --root . --base {self.main}",
            "check_spelling.py", "check_spelling.py", "changelog.py check"])
        self.assertEqual(self.git("rev-parse", "main"), tip)
        self.assertEqual(set(self.git("show-ref", tree=self.origin).splitlines()),
                         {tip + " refs/heads/main", tip + " refs/heads/wip/main", self.base + " refs/heads/other"})
        before = self.snapshot()
        self.assertEqual(self.land().count("\ndone "), 12)
        self.assertEqual(self.snapshot(), before)

    def test_outside(self):
        self.commit(self.tree, "docs/reports-old/file", "outside")
        self.land(error="outside allowed folders")
        self.unlanded()

    def test_preview_real_signs(self):
        # Keep an extra test on main. Comparing directly with the unmerged trial
        # would falsely report its deletion too.
        self.env["REAL_JUDGE"] = "1"
        self.commit(self.tree, "test_old.py", "@skip\ndef test_one(): pass\n")
        self.main = self.commit(self.root, "docs/work/test_main.py", "def test_main(): pass\n")
        self.git("push", "-q", "origin", "main")
        self.report(self.git("rev-parse", "trial"))
        before = self.snapshot()
        for go in (False, True):
            output = self.land(go=go, error="require --approved")
            self.assertIn("\n".join(SIGNS), output)
            self.assertNotIn("test_main.py", output)
            self.assertEqual(self.snapshot(), before)
        self.land(approved=TEXT, signs=SIGNS)

    def test_exact_signs(self):
        for lines in (SIGNS[:1], SIGNS + SIGNS[:1], SIGNS[::-1], [SIGNS[0], SIGNS[1] + " "],
                      [SIGNS[0].replace("now 1", "now 0"), SIGNS[1]]):
            self.land(approved=TEXT, signs=lines, SIGNS="\n".join(SIGNS), error="does not match")
        self.land(approved=TEXT, signs=SIGNS, error="does not match")
        self.unlanded()

    def test_signs_change_after_preview(self):
        self.land(approved=TEXT, signs=SIGNS, SIGNS="\n".join(SIGNS), ACTUAL=SIGNS[0], error="does not match")
        self.unlanded()

    def test_approval_text(self):
        for text in (None, "", " : why", "?: why", "reader:  ", "reader::", "missing colon", "one\ntwo: reason"):
            self.land(approved=text, signs=SIGNS, SIGNS="\n".join(SIGNS), error="WHO: WHY")
        self.land(approved=TEXT, SIGNS="\n".join(SIGNS), error="--sign")
        self.unlanded()

    def test_approval_resume(self):
        report = "\n".join(SIGNS)
        output = self.land(approved=TEXT, signs=SIGNS, SIGNS=report, FAIL="docs_check.py", error="red docs_check.py")
        self.assertIn(TEXT, output)
        self.assertIn(report, output)
        path = self.folder / f"land-{self.checked}.json"
        saved = json.loads(path.read_text())
        self.assertEqual(saved["approval"], dict(text=TEXT, signs=SIGNS))
        self.land(approved="Other: changed", signs=SIGNS, SIGNS=report, error="differs from landing record")
        self.land(SIGNS=SIGNS[0], error="does not match")
        self.land(error="does not match")
        saved["approval"]["text"] = ": missing"
        path.write_text(json.dumps(saved))
        self.land(SIGNS=report, error="WHO: WHY")
        self.unlanded()
        saved["approval"]["text"] = TEXT
        path.write_text(json.dumps(saved))
        output = self.land(SIGNS=report)
        self.assertIn(TEXT, output)
        self.assertIn(report, output)
        self.assertEqual(self.git("rev-parse", "trial"), self.git("rev-parse", "main", tree=self.origin))

    def test_approval_cannot_cover_dash(self):
        self.commit(self.tree, "docs/work/new", "bad \u2014 line")
        self.land(approved=TEXT, signs=SIGNS, SIGNS="\n".join(SIGNS), error="long dash in added line")
        self.unlanded()

    def test_judge_error_with_approval(self):
        for status, line in (("2", SIGNS[0]), ("1", "bad report"), ("0", SIGNS[0])):
            self.land(approved=TEXT, signs=[line], SIGNS=line, STATUS=status, error="loosened.py failed")
        self.unlanded()

    def test_judge(self):
        self.land(error="red loosened.py", FAIL="loosened.py")
        self.unlanded()

    def test_hidden_judge_then_retry(self):
        judge = self.root / JUDGE
        original = judge.read_bytes()
        self.git("update-index", "--assume-unchanged", JUDGE)
        judge.write_text("print('stale pass')\n")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.land(error="hidden index flags", FAIL="loosened.py")
        self.unlanded()
        judge.write_bytes(original)
        self.git("update-index", "--no-assume-unchanged", JUDGE)
        self.land(error="red loosened.py", FAIL="loosened.py")
        self.unlanded()

    def test_hidden_trial_check(self):
        check = "scripts/check_spelling.py"
        self.git("update-index", "--skip-worktree", check, tree=self.tree)
        (self.tree / check).write_text("print('stale pass')\n")
        self.land(error="hidden index flags", FAIL="check_spelling.py")
        self.unlanded()

    def test_committed_judge_import_symlink(self):
        for tree in (self.root, self.tree):
            rule = tree / SDLC / "sign_rule.py"
            rule.unlink()
            rule.symlink_to("iso_dates.py")
            self.git("add", "-A", tree=tree)
            self.git("commit", "-qm", "linked rule", tree=tree)
        self.main = self.git("rev-parse", "main")
        self.git("push", "-q", "origin", "main")
        self.report(self.git("rev-parse", "trial"))
        self.land(error="not a regular judge module")
        self.unlanded()

    def test_cached_judge_import(self):
        # -B alone still reads stale bytecode from the checkout.
        rule = self.root / SDLC / "sign_rule.py"
        original = rule.read_bytes()
        rule.write_text("print('stale pass')\n")
        py_compile.compile(str(rule), invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
        rule.write_bytes(original)
        self.land(error="committed rule", SIGN="1")
        self.unlanded()

    def test_main_moved(self):
        self.land(error="main or trial moved", MOVE="docs_check.py")
        self.assertEqual(self.git("rev-parse", "main^"), self.main)
        self.assertEqual(self.git("rev-parse", "main", tree=self.origin), self.main)

    def test_dash(self):
        self.commit(self.tree, "docs/work/new", "bad \u2014 line")
        self.land(error="long dash")
        self.unlanded()

    def test_copied_dash(self):
        self.git("config", "diff.renames", "copies")
        original = "docs/work/original"
        text = "existing \u2014 line\n"
        self.main = self.commit(self.root, original, text)
        self.git("push", "-q", "origin", "main")
        self.git("merge", "--no-edit", self.main, tree=self.tree)
        (self.tree / "docs/work/copy").write_text(text)
        self.commit(self.tree, original, text + "plain line\n")
        self.assertIn("C100\tdocs/work/original\tdocs/work/copy",
                      self.git("diff", "--name-status", "main", "trial"))
        self.land(error="long dash in added line")
        self.unlanded()

    def test_colored_diff(self):
        self.git("config", "color.diff", "always")
        self.commit(self.tree, "docs/work/new", "bad \u2013 line")
        self.land(error="long dash in added line")
        self.unlanded()

    def test_hidden_diff(self):
        (self.root / ".git/info/attributes").write_text("docs/work/new -diff\n")
        self.commit(self.tree, "docs/work/new", "bad \u2014 line")
        self.land(error="long dash in added line")
        self.unlanded()

    def batch_fixture(self):
        # Keep the real check.sh, selector, pool and batch driver. Only
        # the payloads, skill audit and design check are stand-ins.
        for name in ("check.sh", "check_select.py", "check_pool.py"):
            shutil.copyfile(HERE.parent / SDLC / name, self.tree / SDLC / name)
        (self.tree / "plugins/sdlc/skills").mkdir()
        shell = (self.tree / SDLC / "check.sh").read_text()
        scripts = self.tree / "scripts"
        for file in re.findall(r'"\$root/../../scripts/([\w.-]+)"', shell):
            (scripts / file).touch()
        shutil.copyfile(HERE / "release-check-local.py", scripts / "release-check-local.py")
        (scripts / "plugin-tests.py").write_text("""
def names(top): return []
def pick(top, paths): return set()
if __name__ == '__main__': print(0)
""")
        (scripts / "check-design.sh").write_text('echo design >> "$TRACE"\necho "design gate: 1 checks, 0 failed, 0s"\n')
        (scripts / "check-skill-tests.py").write_text("""
import os, sys
if sys.argv[1] == 'report' and os.getenv('BAD_AUDIT'):
    sys.exit('FAIL skill-tests: missing observation')
""")
        self.job = """
import os, sys, time
from pathlib import Path
name = Path(__file__).name
with open(os.environ['TRACE'], 'a') as stream:
    print(name, file=stream)
if name == os.getenv('BLOCK'):
    time.sleep(25)
if name == os.getenv('RED'):
    sys.exit(1)
"""
        (scripts / "check-packaging.py").write_text(self.job)
        (self.tree / SDLC / "check.py").write_text(self.job)
        # The driver probes an ordinary interpreter with local bytecode.
        # Keep the caller's sitecustomize out of this isolated toolchain.
        self.env.pop("PYTHONPATH", None)
        self.env.update(GITHUB_ACTIONS="false", SDLC_CHECK_JOBS="1", SDLC_CHECK_RECORD=str(self.folder / "check.json"))
        node = self.root.parent / "node"
        node.write_text("#!/bin/sh\necho v22.1.2\n")
        node.chmod(0o755)
        self.env["PATH"] = str(node.parent) + os.pathsep + self.env["PATH"]
        self.start = self.commit(self.tree, ".github/workflows/release-check.yml", "node-version: 22\n")
        for name in ("traces.py", "report.py", "footprint.py"):
            (self.tree / SDLC / name).write_text(self.job)
        self.commit(self.tree, SDLC + "board.py", self.job)
        self.long = [sys.executable, "scripts/release-check-local.py", "--changed", self.start]
        self.trace.write_text("")

    def batch_check(self, *args, status=0, **env):
        self.trace.write_text("")
        result = subprocess.run(self.long + list(args), cwd=self.tree, env=dict(self.env, **env),
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=35)
        self.assertEqual(result.returncode, status, result.stdout)
        self.output = result.stdout
        return self.trace.read_text().splitlines()

    def test_repair(self):
        self.batch_fixture()
        self.assertEqual(self.batch_check(RED="report.py", status=1),
                         ["traces.py", "report.py", "check.py", "board.py", "footprint.py", "check-packaging.py", "design"])
        ordinary = self.folder / "check.json.changed"
        first = ordinary.read_bytes()
        self.assertEqual(json.loads(first)["jobs"]["report"]["rc"], 1)
        head = self.commit(self.tree, SDLC + "board.py", self.job + "# repair\n")
        self.assertEqual(self.batch_check("--rerun"),
                         ["report.py", "check.py", "board.py", "check-packaging.py", "design"])
        self.assertEqual(ordinary.read_bytes(), first)
        self.assertIn("6 jobs, 2 taken over", self.output)
        self.assertIn("1 checks, ran whole", self.output)
        check = runpy.run_path(str(self.tree / "scripts/land-batch.py"))["checked_commit"]
        self.assertEqual(check(self.output.encode(), self.start, self.folder), head)
        self.assertEqual(self.batch_check("--rerun"), ["design"])
        self.assertIn("6 jobs, 6 taken over", self.output)
        self.assertEqual(check(self.output.encode(), self.start, self.folder), head)
        self.assertEqual(self.batch_check("--rerun", BAD_AUDIT="1", status=1), ["design"])
        self.assertNotIn(", proof ", self.output)
        latest = json.loads((self.folder / "batch-last.json").read_bytes())
        results = self.folder / latest["run"] / "results"
        record = json.loads(results.read_bytes())
        record["jobs"].append(dict(name="report", rc=0))
        results.write_text(json.dumps(record))
        self.batch_check("--rerun", status=2)
        self.assertIn("checkpoint or plan changed", self.output)
        self.long[-1] = head
        self.batch_check("--rerun", status=2)
        self.assertIn("different batch base", self.output)

    def test_missing_retry_tool(self):
        self.batch_fixture()
        self.long[-1] = self.git("rev-parse", "HEAD", tree=self.tree)
        self.commit(self.tree, SDLC + "run-selftest.sh", 'echo run >> "$TRACE"\n')
        # Hide any installed shellcheck so removing the stand-in is conclusive.
        tools = self.root.parent
        for name in ("bash", "dirname", "git", "mktemp", "python3", "rm", "uname"):
            (tools / name).symlink_to(shutil.which(name))
        self.env["PATH"] = str(tools)
        shellcheck = tools / "shellcheck"
        shellcheck.write_text('#!/bin/sh\necho shellcheck >> "$TRACE"\nexit 1\n')
        shellcheck.chmod(0o755)
        self.assertIn("shellcheck", self.batch_check(status=1))
        shellcheck.unlink()
        self.batch_check("--rerun", status=2)
        self.assertIn("selected jobs missing from queue: shellcheck", self.output)
        self.assertNotIn(", proof ", self.output)
        shellcheck.write_text('#!/bin/sh\necho shellcheck >> "$TRACE"\n')
        shellcheck.chmod(0o755)
        self.assertEqual(self.batch_check("--rerun"), ["shellcheck", "design"])
        self.assertIn("4 jobs, 3 taken over", self.output)

    def test_missing_selected_job(self):
        self.batch_fixture()
        # The fixture has no docs layout, so docs-repo is legitimately absent.
        self.long[-1] = self.git("rev-parse", "HEAD", tree=self.tree)
        self.commit(self.tree, "docs/test.md", "note")
        self.assertEqual(self.batch_check(), ["check.py", "check-packaging.py", "design"])
        file = SDLC + "check.sh"
        shell = (self.tree / file).read_text()
        job = 'job full traces python3 "$root/scripts/traces.py" selftest'
        self.long[-1] = self.commit(self.tree, file, shell.replace(job, f"if false; then {job}; fi"))
        self.commit(self.tree, SDLC + "traces.py", self.job + "# change\n")
        self.batch_check(RED="traces.py", status=2)
        self.assertIn("selected jobs missing from queue: traces", self.output)
        self.assertNotIn(", proof ", self.output)

    def test_interrupted_batch(self):
        self.batch_fixture()
        with subprocess.Popen(self.long, cwd=self.tree, env=dict(self.env, BLOCK="board.py"),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as child:
            deadline = time.monotonic() + 30
            while child.poll() is None and time.monotonic() < deadline:
                if "board.py" in self.trace.read_text():
                    break
                time.sleep(.05)
            child.terminate()
            output, _ = child.communicate(timeout=10)
            self.assertIn("board.py", self.trace.read_text(), output)
            self.assertNotEqual(child.returncode, 0, output)
        self.assertEqual(self.batch_check("--rerun"), ["board.py", "footprint.py", "check-packaging.py", "design"])
        self.assertIn("6 jobs, 3 taken over", self.output)

    def test_uncovered_job(self):
        self.report(self.checked, ran=[f"job-{i}" for i in range(15)])
        self.land(go=False, error="incomplete batch jobs")
        self.report(self.checked, carried={"job-0": self.base})
        self.land(go=False, error="incomplete batch jobs")
        self.report(self.checked, old_head=self.main)
        self.land(go=False, error="unrelated batch pass")
        invented = [f"made-up-{i}" for i in range(16)]
        self.report(self.checked, ran=invented, selected=sorted(invented + ["job-16"]))
        self.land(go=False, error="batch report differs from recorded jobs")
        self.report(self.checked)
        (self.folder / "batch-earlier/results").unlink()
        self.land(go=False, error="No such file")
        self.report(self.checked)
        (self.folder / "batch-current/results").write_text("{}")
        self.land(go=False, error="checksum")
        path = self.report(self.checked)
        path.write_bytes(path.read_bytes() + b" ")
        self.land(go=False, error="changed batch proof")
        self.unlanded()

    def test_wrong_evidence(self):
        log = self.log.read_text()
        for old, new, reason in (("gate ok", "gate FAILED", "design gate"),
                                 (self.base, self.checked, "wrong long check base"),
                                 (self.checked, self.base, "different batch proof")):
            self.log.write_text(log.replace(old, new))
            self.land(error=reason)
        self.log.write_text(log)
        self.draft.write_text("[]")
        self.land(error="draft differs")
        self.unlanded()

    def test_remote_drift(self):
        self.git("update-ref", "refs/heads/main", self.base, tree=self.origin)
        self.land(error="origin/main moved")
        self.assertEqual(self.git("rev-parse", "main"), self.main)

    def test_trial_branch_switch_before_merge(self):
        self.git("branch", "unrelated", self.checked)
        refs = self.git("show-ref"), self.git("show-ref", tree=self.origin)
        real = shlex.quote(shutil.which("git"))
        wrapper = self.root.parent / "git"
        wrapper.write_text(f"""#!/bin/sh
if test "$PWD" = {shlex.quote(str(self.tree))}; then
    case "$1" in
        merge|update-ref) {real} switch -q unrelated || exit 1 ;;
    esac
fi
exec {real} "$@"
""")
        wrapper.chmod(0o755)
        self.land(error="expected branch trial", PATH=str(wrapper.parent) + os.pathsep + self.env["PATH"])
        self.assertEqual(self.git("symbolic-ref", "HEAD", tree=self.tree), "refs/heads/unrelated")
        self.assertEqual((self.git("show-ref"), self.git("show-ref", tree=self.origin)), refs)
        self.assertEqual(self.git("status", "--porcelain", tree=self.tree), "")
        self.assertFalse((self.tree / "docs/work/item").exists())
        self.unlanded()

    def test_branch_switch_before_fast_forward(self):
        # Same commit on the wrong branch defeats a check of the old SHA alone.
        self.git("branch", "unrelated", self.main)
        real = shlex.quote(shutil.which("git"))
        wrapper = self.root.parent / "git"
        wrapper.write_text(f"""#!/bin/sh
if test "$PWD" = {shlex.quote(str(self.root))}; then
case "$*" in
    "merge --ff-only"*|"update-ref --stdin"*) {real} switch -q unrelated || exit 1 ;;
esac
fi
exec {real} "$@"
""")
        wrapper.chmod(0o755)
        self.land(error="expected branch main", PATH=str(wrapper.parent) + os.pathsep + self.env["PATH"])
        self.assertEqual(self.git("symbolic-ref", "HEAD"), "refs/heads/unrelated")
        self.assertEqual(self.git("rev-parse", "unrelated"), self.main)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.unlanded()

    def trial_obstruction(self, name):
        (self.root / ".git/info/exclude").write_text(name + "\n")
        path = self.tree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("private trial changes")
        self.assertEqual(self.git("status", "--porcelain", tree=self.tree), "")
        refs = self.git("show-ref"), self.git("show-ref", tree=self.origin)
        self.land(error="occupied destination")
        self.assertEqual(path.read_text(), "private trial changes")
        self.assertEqual((self.git("show-ref"), self.git("show-ref", tree=self.origin)), refs)
        self.assertEqual(self.git("status", "--porcelain", tree=self.tree), "")
        self.assertFalse((self.folder / "MERGE_HEAD").exists())

    def test_ignored_trial_file(self):
        self.trial_obstruction("docs/work/item")

    def test_ignored_trial_directory(self):
        self.trial_obstruction("docs/work/item/subfolder/private")

    def test_ignored_trial_parent(self):
        self.trial_obstruction("docs/work")

    def test_unrelated_ignored_file(self):
        (self.root / ".git/info/exclude").write_text("docs/work/notes\n")
        notes = self.tree / "docs/work/notes"
        notes.parent.mkdir(parents=True)
        notes.write_text("keep")
        self.land()
        self.assertEqual(notes.read_text(), "keep")

    def test_checkout_obstruction(self):
        self.commit(self.tree, "docs/reports/new", "checked")
        (self.root / ".git/info/exclude").write_text("docs/reports/new\n")
        path = self.root / "docs/reports/new"
        path.parent.mkdir(parents=True)
        path.write_text("private")
        self.land(error="occupied destination")
        self.assertEqual(path.read_text(), "private")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.unlanded()

    def test_carriage_return_collision(self):
        name = "docs/reports/note\r.md"
        self.commit(self.tree, name, "incoming")
        (self.root / ".git/info/exclude").write_text("docs/reports/*\n")
        path = self.root / name
        path.parent.mkdir(parents=True)
        path.write_text("private")
        self.assertEqual(self.git("status", "--porcelain"), "")
        output = self.land(error="occupied destination")
        self.assertIn(repr(name), output)
        self.assertEqual(path.read_text(), "private")
        self.unlanded()

    def test_crlf_trial_collision(self):
        name = "docs/work/item\r\n.md"
        self.main = self.commit(self.root, name, "incoming")
        self.git("push", "-q", "origin", "main")
        (self.root / ".git/info/exclude").write_text("docs/work/*\n")
        path = self.tree / name
        path.parent.mkdir(parents=True)
        path.write_text("private")
        self.assertEqual(self.git("status", "--porcelain", tree=self.tree), "")
        self.land(error="occupied destination")
        self.assertEqual(path.read_text(), "private")
        self.assertEqual(self.git("rev-parse", "trial"), self.checked)
        self.unlanded()

    def test_abort_after_checkout(self):
        real = shlex.quote(shutil.which("git"))
        wrapper = self.root.parent / "git"
        wrapper.write_text(f"""#!/bin/sh
if test "$1" = update-ref && test "$PWD" = {shlex.quote(str(self.root))}; then
    while read -r line; do
        if test "$line" = commit; then echo abort; break; fi
        echo "$line"
    done | {real} "$@"
    exit $?
fi
exec {real} "$@"
""")
        wrapper.chmod(0o755)
        self.land(error="failed ref transaction", PATH=str(wrapper.parent) + os.pathsep + self.env["PATH"])
        self.unlanded()
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.land()

    def interrupt_checkout(self, sig, trial=False):
        tree = self.tree if trial else self.root
        real = shlex.quote(shutil.which("git"))
        wrapper = self.root.parent / "git"
        wrapper.write_text(f"""#!/bin/sh
if test "$1" = read-tree && test "$PWD" = {shlex.quote(str(tree))}; then
    {real} "$@" || exit 1
    echo "sending {sig} after checkout" >&2
    kill -{sig} "$PPID"
    exit 0
fi
exec {real} "$@"
""")
        wrapper.chmod(0o755)
        self.land(error=f"sending {sig} after checkout", PATH=str(wrapper.parent) + os.pathsep + self.env["PATH"])
        self.assertEqual(self.git("status", "--porcelain", tree=tree), "")
        if trial:
            self.unlanded()
            self.assertEqual(self.git("show", "-s", "--format=%P", "trial"), self.checked + " " + self.main)
            self.assertIn("next compare with checked commit", self.land(go=False))
        else:
            self.assertEqual(self.git("rev-parse", "main"), self.git("rev-parse", "trial"))
            self.assertEqual(self.git("rev-parse", "main", tree=self.origin), self.main)
            self.assertEqual(self.git("rev-parse", "wip/main", tree=self.origin), self.base)
            self.assertIn("next push main", self.land(go=False))
        self.land()
        before = self.snapshot()
        self.land()
        self.assertEqual(self.snapshot(), before)

    def test_sigint_after_trial_checkout(self):
        self.interrupt_checkout("INT", trial=True)

    def test_sigint_after_checkout(self):
        self.interrupt_checkout("INT")

    def test_sigterm_after_checkout(self):
        self.interrupt_checkout("TERM")

    def remote_advance(self, when):
        self.git("config", "user.name", "Other", tree=self.origin)
        self.git("config", "user.email", "other@example.invalid", tree=self.origin)
        new = self.git("commit-tree", "main^{tree}", "-p", self.main, "-m", "concurrent", tree=self.origin)
        real = shlex.quote(shutil.which("git"))
        wrapper = self.root.parent / "git"
        marker = self.root.parent / "checkout-started"
        wrapper.write_text(f"""#!/bin/sh
if test "$PWD" = {shlex.quote(str(self.root))}; then
    if test "$1" = read-tree && test "$4" = {self.main}; then
        touch {shlex.quote(str(marker))}
    fi
    if test "$1" = {when} && ! test -f {shlex.quote(str(marker))}.moved; then
        {real} --git-dir={shlex.quote(str(self.origin))} update-ref refs/heads/main {new} {self.main} || exit 1
        touch {shlex.quote(str(marker))}.moved
    fi
fi
exec {real} "$@"
""")
        wrapper.chmod(0o755)
        self.land(error="origin/main moved", PATH=str(wrapper.parent) + os.pathsep + self.env["PATH"])
        self.assertEqual(self.git("rev-parse", "main"), self.main)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("rev-parse", "main", tree=self.origin), new)
        self.assertEqual(self.git("rev-parse", "wip/main", tree=self.origin), self.base)
        self.assertEqual(marker.exists(), when == "read-tree")

    def test_remote_advance_before_prepare(self):
        self.remote_advance("update-ref")

    def test_remote_advance_during_checkout(self):
        self.remote_advance("read-tree")

    def test_main_lease_race(self):
        real = shlex.quote(shutil.which("git"))
        wrapper = self.root.parent / "git"
        wrapper.write_text(f"""#!/bin/sh
case "$*" in
    push*:refs/heads/main)
        {real} --git-dir={shlex.quote(str(self.origin))} update-ref refs/heads/main {self.base} ;;
esac
exec {real} "$@"
""")
        wrapper.chmod(0o755)
        self.land(error="stale info", PATH=str(wrapper.parent) + os.pathsep + self.env["PATH"])
        self.assertEqual(self.git("rev-parse", "main", tree=self.origin), self.base)
        self.assertEqual(self.git("rev-parse", "wip/main", tree=self.origin), self.base)

    def test_lease_race(self):
        # Change the backup after inspection, before Git advertises the push refs.
        real = shlex.quote(shutil.which("git"))
        wrapper = self.root.parent / "git"
        wrapper.write_text(f"""#!/bin/sh
if test "$1" = push; then
    case "$*" in
        *:refs/heads/wip/main)
            {real} --git-dir={shlex.quote(str(self.origin))} update-ref refs/heads/wip/main {self.main} ;;
    esac
fi
exec {real} "$@"
""")
        wrapper.chmod(0o755)
        self.land(error="stale info", PATH=str(wrapper.parent) + os.pathsep + self.env["PATH"])
        self.assertEqual(self.git("rev-parse", "wip/main", tree=self.origin), self.main)

    def test_stale_trial_after_interrupt(self):
        self.land(error="red changelog.py", FAIL="changelog.py")
        self.commit(self.tree, "docs/work/item", "changed during pause")
        self.land(error="trial moved")
        self.unlanded()

    def test_interrupted_push_and_stale_lease(self):
        hook = self.origin / "hooks/update"
        hook.write_text('#!/bin/sh\ntest "$1" != refs/heads/wip/main\n')
        hook.chmod(0o755)
        self.land(error="hook declined")
        hook.unlink()
        log = self.log.read_text()
        self.log.write_text(log.replace("jobs ok", "jobs FAILED"))
        self.land(error="no successful selected jobs")
        self.assertEqual(self.git("rev-parse", "wip/main", tree=self.origin), self.base)
        self.log.write_text(log)
        self.assertIn("next push wip/main", self.land(go=False))
        self.git("update-ref", "refs/heads/wip/main", self.main, tree=self.origin)
        self.git("fetch", "-q", "origin")
        self.land(error="origin/wip/main moved")
        self.assertEqual(self.git("rev-parse", "wip/main", tree=self.origin), self.main)
        self.git("update-ref", "refs/heads/wip/main", self.base, tree=self.origin)
        self.land()
        self.assertEqual(self.git("rev-parse", "wip/main", tree=self.origin), self.git("rev-parse", "trial"))


class LandingSuite(unittest.TestSuite):
    """Parallelize only direct runs. LAND_BATCH_JOBS=1 keeps them serial."""

    @staticmethod
    def run_case(case):
        # Record unittest's result callbacks privately, then replay them in
        # source suite order on the runner thread, including real tracebacks.
        events = Mock(spec=unittest.TestResult, failfast=False, shouldStop=False)
        case(events)
        return events.method_calls

    def run(self, result, debug=False):
        cpus = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
        jobs = min(cpus, 4, int(os.environ.get("LAND_BATCH_JOBS", "4")))
        if debug or result.failfast or result.buffer or jobs <= 1 or self.countTestCases() <= 1:
            return super().run(result, debug)
        if not all(isinstance(case, Landing) for case in self):
            return super().run(result, debug)

        try:
            Landing.setUpClass()
            pool = ThreadPoolExecutor(max_workers=jobs)
            try:
                for events in pool.map(self.run_case, self):
                    for name, args, kwargs in events:
                        getattr(result, name)(*args, **kwargs)
                    if result.shouldStop:
                        break
            finally:
                pool.shutdown(cancel_futures=True)
                Landing.tearDownClass()
        finally:
            Landing.doClassCleanups()
            for _, error, _ in Landing.tearDown_exceptions:
                raise error
        return result


if __name__ == "__main__":
    loader = unittest.TestLoader()
    loader.suiteClass = LandingSuite
    unittest.main(testLoader=loader)

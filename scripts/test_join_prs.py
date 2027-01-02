"""Offline trial cases. All refs, files, generator stubs and commits live in a temporary repository."""
import importlib.util
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

GATE = "python3 plugins/sdlc/scripts/gate_lock.py run --need compute_units=6 --nice -- "
CHECKS = GATE + "python3 scripts/release-check-local.py --changed "
RERUN = GATE + "bash plugins/sdlc/scripts/check.sh --changed "
DESIGN = GATE + "bash scripts/check-design.sh --changed "
SCRIPT = Path(__file__).with_name("join-prs.py").resolve()
sys.path.insert(0, str(SCRIPT.parents[1] / "plugins/sdlc/scripts"))
from module_copy import copy_modules

spec = importlib.util.spec_from_file_location("join", SCRIPT)
join = importlib.util.module_from_spec(spec)
spec.loader.exec_module(join)
AGENT = "plugins/sdlc/adapters/codex/agents/sdlc-builder-l1.toml"
STUB = """
from pathlib import Path
import sys
agent = Path(%r)
if '--check' in sys.argv:
    assert agent.read_text() == 'generated'
    print('verified', __file__)
else:
    agent.write_text('generated')
"""


QUICK = {
    "scripts/check-packaging.py": [],
    "scripts/check_spelling.py": [],
    "plugins/sdlc/scripts/docs_check.py": ["--root", ".", "--base", "main"],
    "plugins/sdlc/scripts/changelog.py": ["check"],
    "plugins/sdlc/scripts/loosened.py": ["signs", "main", "HEAD"],
}


class Trial(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.tree = self.root / ".worktrees/trial"
        self.git("init", "-q", "-b", "main")
        # Git would repack in the background and remove folders while a test still adds files.
        self.git("config", "maintenance.auto", "false")
        self.git("config", "gc.auto", "0")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("remote", "add", "origin", str(self.root))
        self.write(".git/gh", """#!/usr/bin/env python3
import sys
command, endpoint, *options = sys.argv[1:]
assert command == 'api' and options == ['--jq', '.title']
assert endpoint.startswith('repos/{owner}/{repo}/pulls/')
number = int(endpoint.split('/')[-1])
print({2: 'no ticket', 3: 'T-0001 or T-0002'}.get(number, f'Work (T-{number+1000})'))
""")
        (self.root / ".git/gh").chmod(0o700)
        self.write(AGENT, "generated")
        for host in ("codex", "claude"):
            self.write(f"plugins/sdlc/scripts/{host}_roles.py", STUB % AGENT)
        for script, args in QUICK.items():
            self.write(script, f"""
import sys
from pathlib import Path
assert sys.argv[1:] == {args!r}
assert Path.cwd().name == 'trial'
if Path('fault').exists() and Path(__file__).name == 'docs_check.py':
    sys.exit('bad document')
if Path(__file__).name == 'docs_check.py':
    print('warning D-10 docs/example.md: link does not resolve: bad.md')
    print('docs_check: 3 older warnings')
print('verbose check output')
""")
        self.write("plugins/design/CHANGELOG.md", "history")
        self.write("ordinary", "base")
        self.write(".gitignore", ".worktrees/\n")
        self.base = self.record()
        self.git("worktree", "add", "--detach", "-q", "other", self.base)
        self.write("other/ordinary", "private")
        self.write("untracked", "untouched")

    def write(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)

    def git(self, *args, tree=None):
        return join.git(tree or self.root, *args)

    def record(self):
        self.git("add", "--", ".", ":(exclude)other", ":(exclude)untracked")
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def head(self, n, changes, start="main"):
        self.git("switch", "--detach", "-q", start)
        for path, value in changes.items():
            self.write(path, value)
        sha = self.record()
        self.git("update-ref", f"refs/pull/{n}/head", sha)
        self.git("switch", "-q", "main")
        return f"{n}@{sha}"

    def command(self, *args, ok=True):
        result = subprocess.run([sys.executable, SCRIPT, "trial", *args], cwd=self.root,
                                env=dict(os.environ, PATH=str(self.root / ".git") + os.pathsep + os.environ["PATH"]),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stdout)
        return result.stdout

    def tearDown(self):
        self.assertEqual(self.git("rev-parse", "main"), self.base)
        self.assertEqual((self.root / "untracked").read_text(), "untouched")
        self.assertEqual((self.root / "other/ordinary").read_text(), "private")
        self.assertEqual(self.git("stash", "list"), "")

    def test_pin(self):
        self.head(1, {"one": "1"})
        self.assertIn("#1", self.command("1@" + self.base, ok=False))
        self.assertFalse(self.tree.exists())

    def draft(self, output):
        path = Path(re.search(r"^Settlement draft: (.+)$", output, re.M)[1])
        self.assertEqual(path.parent, join.state_file(self.tree).parent)
        return json.loads(path.read_text())

    def commands(self, output, base):
        lines = [line for line in output.splitlines() if line.startswith(GATE)]
        self.assertEqual(lines, [CHECKS + base, RERUN + base + " --rerun", DESIGN + base])
        self.assertEqual(json.loads(join.state_file(self.tree).read_text())["base"], base)
        return [line.removeprefix(GATE).split() for line in lines]

    def test_legacy_trial(self):
        self.command(self.head(1, {"one": "1"}))
        path = join.state_file(self.tree)
        state = json.loads(path.read_text())
        del state["base"]
        path.write_text(json.dumps(state))
        out = self.command("--continue")
        self.assertIn(f"New base {self.base}. Run the whole batch check", out)
        self.commands(out, self.base)

    def test_add(self):
        one = self.head(1, {"one": "1"})
        two = self.head(2, {"two": "2"})
        three = self.head(3, {"three": "3"}, two.split("@")[1])
        rows = [dict(pr=1, ticket="T-1001", head=one.split("@")[1])]
        self.assertEqual(self.draft(self.command(one[:10])), rows)
        tip = self.git("rev-parse", "trial")
        original = self.base
        self.write("latest", "new main")
        self.base = self.record()
        out = self.command("--add", three, two)
        self.commands(out, original)
        self.commands(self.command("--continue"), original)
        self.assertIn("Bringing local main at " + self.base, out)
        self.assertIn("Joined: #" + one + " #" + two + " #" + three, out)
        self.assertEqual(self.git("rev-parse", "trial~3"), tip)
        self.assertEqual(self.git("rev-parse", "trial~2^2"), self.base)
        for n, spec in enumerate((two, three), 2):
            self.assertIn(f"#{n}: expected one ticket", out)
            rows.append(dict(pr=n, ticket="", head=spec.split("@")[1]))
        self.assertEqual(self.draft(out), rows)
        self.assertEqual(self.git("status", "--porcelain", tree=self.tree), "")

    def test_add_after_commits(self):
        self.command(self.head(1, {"one": "1"}))
        two = self.head(2, {"two": "2"})
        state = join.state_file(self.tree)
        before = state.read_bytes()
        commits = []
        for n in (1, 2):
            path = f"changelog.d/{n}.md"
            self.write(self.tree / path, str(n))
            self.git("add", path, tree=self.tree)
            self.git("commit", "-qm", f"Record fix {n}", tree=self.tree)
            commits.append(self.git("rev-parse", "trial"))
        (self.tree / "one").write_text("pending")
        self.assertIn("unrelated changes", self.command("--add", two, ok=False))
        self.assertEqual(state.read_bytes(), before)
        (self.tree / "one").write_text("1")
        out = self.command("--add", two)
        for n, sha in enumerate(commits, 1):
            self.assertIn(f"{sha} Record fix {n}", out)
        self.assertEqual(self.git("rev-parse", "trial^"), commits[-1])
        self.assertEqual([row["pr"] for row in self.draft(out)], [1, 2])

    def test_add_after_merging_main(self):
        self.command(self.head(1, {"one": "1"}))
        self.write("latest", "new main")
        self.base = self.record()
        self.git("merge", "-q", "--no-edit", "main", tree=self.tree)
        head = self.git("rev-parse", "trial")
        self.git("update-ref", "refs/pull/3/head", head)
        self.assertIn("already joined", self.command("--add", "3@" + head, ok=False))
        out = self.command("--add", self.head(2, {"two": "2"}))
        self.assertNotIn("Bringing local main", out)
        self.assertEqual(self.git("rev-parse", "trial^"), head)

    def test_add_diverged(self):
        self.command(self.head(1, {"one": "1"}))
        two = self.head(2, {"two": "2"})
        state = join.state_file(self.tree)
        before = state.read_bytes()
        tip = self.git("rev-parse", "trial")
        self.git("commit", "--amend", "-qm", "Replace join", tree=self.tree)
        head = self.git("rev-parse", "trial")
        out = self.command("--add", two, ok=False)
        self.assertIn(tip, out)
        self.assertIn(head, out)
        self.assertEqual(self.git("rev-parse", "trial"), head)
        self.assertEqual(state.read_bytes(), before)
        self.assertEqual(self.git("status", "--porcelain", tree=self.tree), "")
        self.assertFalse((state.parent / "MERGE_HEAD").exists())

    def test_missing_entries(self):
        one = self.head(1, {"changelog.d/a.md": "a"})
        two = self.head(2, {"two": "2"}, one.split("@")[1])
        three = self.head(3, {"plugins/design/changelog.d/b.md": "b"})
        four = self.head(4, {"four": "4"})
        first = self.command(two, one)
        self.assertIn("Note: #2 brings no changelog entry", first)
        self.assertNotIn("Note: #1", first)
        out = self.command("--add", three, four)
        self.assertEqual(re.findall(r"^Note: #(\d+) brings no changelog entry$", out, re.M), ["2", "4"])
        self.commands(out, self.base)

    def test_entries_from_two_parents(self):
        one = self.head(1, {"changelog.d/a.md": "a"})
        two = self.head(2, {"changelog.d/b.md": "b"})
        heads = [one, two]
        for n in (3, 4, 5):
            self.git("switch", "--detach", "-q", one.split("@")[1])
            self.git("merge", "-q", "--no-commit", two.split("@")[1])
            self.write(f"feature-{n}", "feature")
            if n == 4:
                self.write("changelog.d/c.md", "c")
            if n == 5:
                self.git("mv", "changelog.d/b.md", "changelog.d/renamed.md")
            sha = self.record()
            self.git("update-ref", f"refs/pull/{n}/head", sha)
            self.git("switch", "-q", "main")
            heads.append(f"{n}@{sha}")
        out = self.command(*heads)
        self.assertEqual(re.findall(r"^Note: #(\d+) brings no changelog entry$", out, re.M), ["3", "5"])

    def test_add_refusals(self):
        one = self.head(1, {"one": "1"})
        two = self.head(2, {"two": "2"})
        self.command(one)
        tip = self.git("rev-parse", "trial")
        self.assertIn("expected number@commit", self.command("--add", "wrong", ok=False))
        self.assertIn("#2 expected", self.command("--add", "2@" + self.base, ok=False))
        self.assertIn("already joined", self.command("--add", one, ok=False))
        self.git("update-ref", "refs/pull/4/head", one.split("@")[1])
        self.assertIn("already joined", self.command("--add", "4@" + one.split("@")[1], ok=False))
        (self.tree / "extra").write_text("keep")
        self.assertIn("unrelated changes", self.command("--add", two, ok=False))
        self.assertEqual(self.git("rev-parse", "trial"), tip)
        self.assertEqual((self.tree / "extra").read_text(), "keep")

    def test_add_main_conflict(self):
        self.command(self.head(1, {"ordinary": "trial"}))
        two = self.head(2, {"two": "2"})
        self.write("ordinary", "main")
        self.base = self.record()
        self.assertIn("ordinary", self.command("--add", two, ok=False))
        (self.tree / "ordinary").write_text("trial")
        self.git("add", "ordinary", tree=self.tree)
        self.assertIn("unfinished join", self.command("--add", two, ok=False))
        self.assertFalse((self.tree / "two").exists())
        self.assertEqual([row["pr"] for row in self.draft(self.command("--continue"))], [1, 2])
        self.assertEqual((self.tree / "two").read_text(), "2")

    def test_spelling(self):
        out = self.command(self.head(1, {"scripts/check_spelling.py": "raise SystemExit(1)"}), ok=False)
        self.assertIn("quick scripts/check_spelling.py FAIL", out)
        self.assertNotIn(GATE, out)

    def test_stack(self):
        one = self.head(1, {"one": "1"})
        two = self.head(2, {"two": "2"}, one.split("@")[1])
        output = self.command(two, one)
        self.assertIn("#2 contains #1", output)
        self.assertIn("Joined: #" + one + " #" + two, output)
        self.commands(output, self.base)
        self.assertEqual(self.git("rev-list", "--first-parent", "--count", "main..HEAD", tree=self.tree), "2")
        for ref, entry in [("HEAD^1^2", one), ("HEAD^2", two)]:
            self.assertEqual(self.git("rev-parse", ref, tree=self.tree), entry.split("@")[1])

    def test_batch_checks(self):
        # Run the printed options through both real parsers. Stop at the pool
        # and browser boundary so this test never starts the suite recursively.
        base = SCRIPT.parents[1]
        scripts = "plugins/sdlc/scripts/"
        # Keep the reduced selector (no settings scan) and the stubs from setUp.
        omit = {"settings_check.py", "check_pool.py", "tickets.py", "codex_roles.py", "claude_roles.py"}
        omit.update(Path(path).name for path in QUICK if path.startswith(scripts))
        copy_modules(base / scripts / "check_select.py", self.root / scripts, omit=omit)
        self.assertFalse((self.root / scripts / "settings_check.py").exists())
        self.write(scripts + "check_pool.py", """
import json, os, pathlib, sys
jobs = []
for job in sorted(pathlib.Path(sys.argv[2]).iterdir()):
    name = job.read_bytes().split(b'\\0')[0].decode()
    print('queued', name)
    jobs.append(dict(name=name, seconds=1, rc=int(name == os.getenv('FAIL_JOB'))))
pathlib.Path(sys.argv[sys.argv.index('--results') + 1]).write_text(json.dumps(dict(jobs=jobs)))
if any(job['rc'] for job in jobs):
    sys.exit(1)
print(f'check: {len(jobs)} jobs ok in 1s')
""")

        # With check-design.sh present the queue requires repository scripts.
        # Keep their names, but no real jobs or audit in this fixture.
        shell = (base / scripts / "check.sh").read_text()
        self.write(scripts + "check.sh", shell)
        for path in re.findall(r'\$root/\.\./\.\./(scripts/[^"]+)', shell):
            (self.root / path).touch()
        self.write("scripts/plugin-tests.py", "def names(top): return []\ndef pick(top, paths): return set()\n")
        copy_modules(base / "scripts/release-check-local.py", self.root / "scripts", omit={"plugin-tests.py"})
        self.write("scripts/check-design.sh", (base / "scripts/check-design.sh").read_text())
        self.write(".github/workflows/release-check.yml", "node-version: 22\n")
        self.write(".gitignore", ".worktrees/\n__pycache__/\n")
        self.write("plugins/design/skills/ui-geometry/scripts/peer-copies.mjs", "")
        self.write("scripts/check-design-browser.sh", 'printf "browser %s %s %s\\n" "$1" "$4" "$5"\n')
        self.write(scripts + "tickets.py", "# original\n")
        self.write("plugins/sdlc/skills/example/SKILL.md", "example")
        self.base = self.record()
        head = self.head(1, {scripts + "tickets.py": "# edited\n", "plugins/design/skills/example/SKILL.md": "changed"})
        # Leave the machine-wide queue alone. Run the commands it would admit.
        wrapper, rerun, design = self.commands(self.command(head), self.base)
        guide = (base / "docs/references/maintainer-guide.md").read_text().splitlines()
        for args in (wrapper, rerun, design):
            self.assertIn(GATE + " ".join(args).replace(self.base, '"${base:?}"'), guide)

        def check(*args, expected=0):
            run = subprocess.run(args, cwd=self.tree, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            self.assertEqual(run.returncode, expected, run.stdout)
            return run.stdout

        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", GITHUB_ACTIONS="false")
        self.write("bin/node", '#!/bin/sh\necho v22.0.0\n')
        (self.root / "bin/node").chmod(0o755)
        env["PATH"] = str(self.root / "bin") + os.pathsep + env["PATH"]
        pw = self.root / "browser project"
        for name in ("playwright/package.json", "playwright-core/index.mjs"):
            self.write(pw / "node_modules" / name, "")
        env["DESIGN_PLAYWRIGHT"] = str(pw)
        env["SDLC_CHECK_RECORD"] = str(self.root / ".git/check.json")
        fast = check("bash", "plugins/sdlc/scripts/check.sh", "--fast", "--changed", "main")
        full = check(*wrapper)
        shards = re.findall(r"^job full (ticket_issues-\d+) ", (base / scripts / "check.sh").read_text(), re.M)
        self.assertTrue(shards)
        self.assertEqual(re.findall(r"^queued (ticket_issues-\d+)$", full, re.M), shards)
        self.assertNotIn("queued ticket_issues-", fast)
        self.assertIn("queued check.py", fast)
        self.assertIn(f"browser {pw} --changed-skills example", full)

        env["FAIL_JOB"] = shards[0]
        check(*wrapper, expected=1)
        original = self.base
        self.write("latest", "new main")
        self.base = self.record()
        self.write(self.tree / "docs/repair.md", "repair")
        self.git("add", "docs/repair.md", tree=self.tree)
        self.git("commit", "-qm", "repair", tree=self.tree)
        del env["FAIL_JOB"]
        refused = check(*("main" if arg == original else arg for arg in rerun), expected=2)
        self.assertIn(f"partial record is for {original}", refused)
        retry = check(*rerun)
        self.assertRegex(retry, r"[1-9]\d* jobs taken over")
        self.assertEqual(re.findall(r"^queued (ticket_issues-\d+)$", retry, re.M), shards[:1])
        self.assertIn("queued check.py", retry)
        self.assertIn(f"browser {pw} --changed-skills example", check(*design))

    def test_generated(self):
        # Both heads edit one generated output.
        one = self.head(1, {AGENT: "left", "plugins/sdlc/scripts/codex_roles.py": (STUB % AGENT).replace(
            "== 'generated'", "in ('generated', 'left')"),
            "plugins/sdlc/scripts/claude_roles.py": (STUB % AGENT).replace(
            "== 'generated'", "in ('generated', 'left')")})
        two = self.head(2, {AGENT: "right"})
        out = self.command(one, two)
        self.assertEqual((self.tree / AGENT).read_text(), "generated")
        self.assertEqual(out.count("verified "), 4)
        self.assertEqual(self.git("status", "--porcelain", tree=self.tree), "")

    def test_continue(self):
        one = self.head(1, {"ordinary": "one"})
        two = self.head(2, {"ordinary": "two"})
        three = self.head(3, {"third": "three"})
        self.assertIn("ordinary", self.command(one, two, three, ok=False))
        self.assertFalse((self.tree / "third").exists())
        (self.tree / "ordinary").write_text("human")
        self.git("add", "ordinary", tree=self.tree)
        self.assertIn("Joined: #" + one + " #" + two + " #" + three, self.command("--continue"))
        self.assertEqual((self.tree / "ordinary").read_text(), "human")
        self.assertEqual((self.tree / "third").read_text(), "three")

    def test_entries(self):
        one = self.head(1, {"changelog.d/a.md": "a", "plugins/design/example": "fix"})
        two = self.head(2, {"changelog.d/b.md": "design: b"})
        out = self.command(one, two, "--move-entries")
        for name in ("a", "b"):
            self.assertIn(f"git mv -- changelog.d/{name}.md", out)
            self.assertTrue((self.tree / f"plugins/design/changelog.d/{name}.md").exists())
        self.assertEqual(self.git("status", "--porcelain", tree=self.tree), "")

    def test_repository_entries(self):
        one = self.head(987, {
            "changelog.d/T-1492.md": "### Fixed\n\n- The design landing runs repository browser checks that read "
                                     "a changed skill and explains why they were selected (T-1492)\n",
            "scripts/check-design-browser.sh": "browser", "scripts/check-design.sh": "gate"})
        two = self.head(1003, {
            "changelog.d/T-1502.md": "### Added\n\n- After a repair, the local release check can rerun failed and "
                                     "affected jobs, verify full coverage and finish the design and browser checks "
                                     "in one command (T-1502).\n",
            "docs/references/release.md": "guide", "scripts/release-check-local.py": "check"})
        three = self.head(3, {"scripts/a": "a", "scripts/b": "b", "plugins/design/example": "fixture",
                              "changelog.d/c.md": "design check"})
        out = self.command(one, two, three, "--move-entries")
        self.assertNotIn("changelog.d/", out)
        for name in ("T-1492", "T-1502", "c"):
            self.assertTrue((self.tree / f"changelog.d/{name}.md").exists())

    def test_ambiguous_entries(self):
        one = self.head(1, {"scripts/check": "gate", "plugins/design/example": "fix",
                            "changelog.d/a.md": "design checks"})
        two = self.head(2, {"plugins/context/CHANGELOG.md": "history", "plugins/design/another": "fix",
                            "changelog.d/b.md": "design and context"})
        out = self.command(one, two, "--move-entries")
        self.assertNotIn("git mv", out)
        for name in ("a", "b"):
            self.assertRegex(out, rf"changelog.d/{name}.md.*\?")
            self.assertTrue((self.tree / f"changelog.d/{name}.md").exists())

    def test_signs_need_approval(self):
        head = self.head(1, {"plugins/sdlc/scripts/loosened.py":
                             "print('removed test')\nprint('raised limit')\nraise SystemExit(1)\n"})
        for args in [(head,), ("--continue",)]:
            out = self.command(*args)
            self.assertIn("loosened.py signs main HEAD needs approval: removed test raised limit", out)
            self.commands(out, self.base)

    def test_signs_error(self):
        head = self.head(1, {"plugins/sdlc/scripts/loosened.py":
                             "print('cannot compare')\nraise SystemExit(2)\n"})
        out = self.command(head, ok=False)
        self.assertIn("loosened.py signs main HEAD FAIL (exit 2) cannot compare", out)
        self.assertNotIn(GATE, out)

    def test_quick_checks(self):
        one = self.head(1, {"first": "one"})
        two = self.head(2, {"fault": "two"})
        out = self.command(one, two, ok=False)
        self.assertIn("bad document", out)
        self.assertNotIn(GATE, out)
        tip = self.git("rev-parse", "HEAD", tree=self.tree)
        self.assertIn("bad document", self.command("--continue", ok=False))
        (self.tree / "fault").unlink()
        retry = self.command("--continue")
        self.assertEqual(tip, self.git("rev-parse", "HEAD", tree=self.tree))
        self.commands(retry, self.base)
        self.assertIn("warning D-10 docs/example.md: link does not resolve: bad.md", retry)
        self.assertIn("3 older warnings", retry)
        for result in (out, retry):
            self.assertNotIn("verbose check output", result)
            lines = [line for line in result.splitlines() if line.startswith("quick ")]
            self.assertEqual(len(lines), len(QUICK))
            for line, script in zip(lines, QUICK):
                self.assertIn(script, line)
                self.assertIn("FAIL" if result == out and "docs_check" in script else "PASS", line)

    def test_refuse_ordinary(self):
        with patch.object(subprocess, "run") as run, self.assertRaisesRegex(ValueError, "ordinary"):
            join.generators(self.root, {AGENT, "ordinary"})
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()

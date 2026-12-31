"""Exercise the report command against the real release template and saved outputs."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CHECKS = runpy.run_path(str(HERE / "prepare-release.py"))["CHECKS"]
URL = "https://github.com/kimgranlund/nonoun-work/actions/runs/"


class Report(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True, env=self.env).strip()

    def commit(self):
        self.git("add", "report.md", "plugins")
        self.git("-c", "user.name=test", "-c", "user.email=test@example.org", "-c", "commit.gpgsign=false",
                 "commit", "-qm", "release fixture")
        return self.git("rev-parse", "HEAD")

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.env = dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ["PATH"])
        self.git("init", "-q")
        self.report = self.root / "report.md"
        self.names = [s.format(release="1.0.99") for s in CHECKS]
        self.original = "# Release 1.0.99 (date)\n\n## Verification\n\n| Check | Result |\n|---|---|\n" + "".join(
            f"| {s} | PENDING |\n" for s in self.names)
        self.report.write_text(self.original)
        self.manifest = self.root / "plugins/example/.claude-plugin/plugin.json"
        self.manifest.parent.mkdir(parents=True)
        self.manifest.write_text('{"name":"example","version":"1.0.0"}')
        self.run = dict(id=42, head_sha=self.commit(), event="workflow_dispatch", head_branch="main",
                        path=".github/workflows/release-check.yml", status="completed", conclusion="success")
        self.manifest.write_text('{"name":"example","version":"1.1.0"}')
        self.head = self.commit()
        gh = self.root / "gh"
        gh.write_text('#!/bin/sh\n[ "$*" = "api repos/kimgranlund/nonoun-work/actions/runs/42" ] || exit 2\ncat run.json\n')
        gh.chmod(0o755)
        self.log = "".join(f"release report: {s}, 12s, commit {self.head}\n" for s in (
            "full check ok, 165 jobs, tier full", "design gate ok, 43 checks",
            "browser suite ok, 27 checks, 9 ran, 18 reused"))
        self.back = (f"| {self.names[-2]} | 14 manifests match, both catalogs name 7 plugins, "
                     "downloaded `fill-worksheet.mjs` matches its checksum `012345678abc` |\n"
                     f"| {self.names[-1]} | success, [run 62]({URL}62) in 400 s |\n")

    def call(self, log=None, back=None, write=True, error=None, **data):
        (self.root / "run.json").write_text(json.dumps({**self.run, **data}))
        (self.root / "out").write_text(back if back is not None else self.log if log is None else log)
        args = ["--read-back", "out"] if back is not None else ["--local", "out", "--run", "42"]
        before = self.report.read_bytes()
        result = subprocess.run([sys.executable, str(HERE / "fill-release-report.py"), "report.md", *args,
                                 *(["--write"] if write else [])], cwd=self.root, env=self.env,
                                capture_output=True, text=True)
        if error or not write:
            self.assertEqual(self.report.read_bytes(), before)
        self.assertEqual(result.returncode, int(bool(error)), result.stderr)
        if error:
            self.assertIn(error, result.stderr)
        return result.stdout

    def test_preview_write_and_tag(self):
        self.assertIn("165 jobs ok", self.call(write=False))
        self.call()
        text = self.report.read_text()
        self.assertEqual(text.count("PENDING"), 2)
        for needle in ("PASS", "definitions verified", "43 checks", "9 ran, 18 reused", self.head, URL + "42"):
            self.assertIn(needle, text)
        self.commit()
        self.call(back=self.back)
        self.assertEqual(self.report.read_text(), text[:text.index("| Published")] + self.back)

    def test_repeat_notes(self):
        attempts = [dict(rc=rc, time=f"2026-12-31T12:00:0{i}.000000+00:00", seconds=2.5)
                    for i, rc in enumerate((7, 4, 0))]
        log = "".join(f"release repeat: {name} {json.dumps(attempts)}, commit {self.head}\n"
                      for name in ("run-selftest", "other")) + self.log
        self.call(log=log.replace(self.head, "a"*40, 1), error="different release commit")
        self.call(log=log.replace(json.dumps(attempts), json.dumps(attempts[:2])), error="failure then pass")
        self.assertIn("## Checks that failed before passing", self.call(log=log, write=False))
        self.call(log=log)
        draft = self.report.read_text()
        for name in ("run-selftest", "other"):
            self.assertEqual(draft.count(f"- `{name}` failed (exit 7)"), 1)
        for text in ("exit 4", "passed in 2.5 s", "12:00:02", "Cause: PENDING | Ticket: PENDING"):
            self.assertEqual(draft.count(text), 2)
        start = draft.index("\n## Checks that failed")
        end = draft.index("\n## Verification")
        moved = draft[:start] + draft[end:] + draft[start:end]
        for broken in (moved, moved.replace("## Checks that failed before passing", "## Notes"),
                       draft.replace("before passing\n\n", "before passing\n"),
                       draft.replace("## Checks that failed before passing\n", "")):
            self.report.write_text(broken)
            self.commit()
            self.call(back=self.back, error="malformed repeat section")
        for cause, ticket in (("timeout", "PENDING"), ("  ", "#42"), ("timeout", "#42")):
            note = draft.replace("Cause: PENDING", "Cause: " + cause).replace("Ticket: PENDING", "Ticket: " + ticket)
            self.report.write_text(note)
            self.commit()
            self.call(back=self.back, error=None if cause.strip() and ticket == "#42" else "cause and ticket")
        self.assertEqual(self.report.read_text(), note[:note.index("| Published")] + self.back)

    def test_not_run(self):
        def log(names):
            return self.log.replace("165 jobs,", f"3 jobs, not run: {names},")

        self.call(log=log("a a"), error="invalid not run")
        self.call(log=log("a b c d"), error="invalid not run")
        self.call(log=log("pictures packaging codex_roles-generate"))
        text = self.report.read_text()
        self.assertIn("0 jobs ok, 3 not run: pictures, packaging, codex_roles-generate", text)
        for row in self.names[:2]:
            self.assertIn(f"| {row} | not run |", text)

    def test_red(self):
        self.call(log=self.log.replace(self.head, "f"*40), error="commit differs")
        self.call(log=self.log.replace("gate ok", "gate FAILED"), error="red or incomplete")
        self.call(log=self.log.split("browser suite")[0], error="red or incomplete")
        self.call(log=self.log.replace("9 ran", "8 ran"), error="browser counts")
        self.call(conclusion="failure", error="failed or incomplete")
        self.call(head_sha="f"*40, error="outside")
        self.call(event="push", error="manual")
        self.call(back=self.back.replace("success", "failure"), error="tag CI")
        self.call(back=self.back.replace("v1.0.99", "v1.0.98"), error="wrong tag")

    def test_unexpected_change(self):
        self.manifest.write_text('{"name":"different","version":"1.2.0"}')
        tip = self.commit()
        self.call(log=self.log.replace(self.head, tip), error="plugins/example/.claude-plugin/plugin.json")
        (self.root / "plugins/example/script.py").write_text("pass")
        self.call(log=self.log.replace(self.head, self.commit()), error="plugins/example/script.py")

    def test_generated_ticket_records(self):
        work = self.root / "docs/work"
        work.mkdir(parents=True)
        for name in ("ROADMAP.md", "NOTES.md"):
            (work / name).write_text("ticket records")
        self.git("add", "docs")
        self.call(log=self.log.replace(self.head, self.commit()), write=False)
        (work / "unrelated.md").write_text("other changes")
        self.git("add", "docs")
        self.call(log=self.log.replace(self.head, self.commit()), error="docs/work/unrelated.md")

    def test_extra_row(self):
        self.report.write_text(self.original + "| Something new | PENDING |\n")
        self.commit()
        self.call(error="no unique rule")


if __name__ == "__main__":
    unittest.main()

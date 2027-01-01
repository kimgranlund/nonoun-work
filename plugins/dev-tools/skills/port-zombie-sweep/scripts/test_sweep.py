#!/usr/bin/env python3
"""Checks sweep.py on mocked process replies. No real process query, no signal.

Run: python3 -B plugins/dev-tools/skills/port-zombie-sweep/scripts/test_sweep.py
"""
import contextlib
import io
import json
import os
import runpy
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

SWEEP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sweep.py")
START = "Sun Dec 20 10:00:00 2026"


def proc(pid, ppid=1, ports=(5021,), cwd="/project", args="node demo", start=START, uid="501"):
    return dict(pid=pid, ppid=ppid, ports=ports, cwd=cwd, args=args, lstart=start, uid=uid, etime="00:31")


APPROVED = proc(91001)
SECOND = [APPROVED,
          proc(91002, ports=(5022,), cwd="/"),    # service-like: root cwd
          proc(91003, ports=(5023,), cwd=None),   # service-like: unknown cwd
          proc(91004, ppid=42, ports=(5024,)),    # live parent
          proc(91005, ports=(5025,))]             # eligible, but nobody selected it


class Sweep(unittest.TestCase):
    def sweep(self, procs, *argv, gone=()):
        """Run sweep.py over `procs`; return (stdout, stderr, exit code)."""
        def reply(cmd, **_):
            self.assertIn(cmd[0], ("lsof", "ps"), "only read-only queries may run")
            if cmd[0] == "ps":  # answer exactly the columns asked for
                cols = [c.rstrip("=") for c in cmd[cmd.index("-o") + 1].split(",")]
                text = "".join(" ".join(str(p[c]) for c in cols) + "\n" for p in procs)
            elif "cwd" in cmd:
                text = "".join(f"p{p['pid']}\nn{p['cwd']}\n" for p in procs if p["cwd"])
            else:
                text = "".join(f"p{p['pid']}\n" + "".join(f"n127.0.0.1:{n}\n" for n in p["ports"])
                               for p in procs)
            return SimpleNamespace(stdout=text, returncode=0)

        out, err, code = io.StringIO(), io.StringIO(), 0
        with patch("subprocess.run", side_effect=reply), \
                patch("subprocess.Popen", side_effect=AssertionError("no process may start")), \
                patch("os.system", side_effect=AssertionError("no shell may start")), \
                patch("os.kill") as kill, patch("os.killpg") as killpg, \
                patch("os.path.isdir", side_effect=lambda p: p not in gone), \
                patch("sys.argv", ["sweep.py", *argv]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                runpy.run_path(SWEEP, run_name="__main__")
            except SystemExit as e:
                code = e.code or 0
        self.assertEqual(kill.call_count + killpg.call_count, 0, "sweep.py sent a signal")
        return out.getvalue(), err.getvalue(), code

    def recheck(self, before, after, *pids, gone_before=(), gone_after=(), edit=None, flags=()):
        out, err, code = self.sweep(before, "--snapshot", *flags, gone=gone_before)
        self.assertEqual(code, 0, err)
        snap = json.loads(out)
        if edit:
            edit(snap)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "snapshot.json")
            with open(path, "w") as f:
                json.dump(snap, f)
            chosen = [a for p in pids for a in ("--pid", str(p))]
            out, err, code = self.sweep(after, "--recheck", path, *chosen, gone=gone_after)
        return out.split(), err, code

    def skipped(self, reason, before, after, *pids, **kw):
        out, err, code = self.recheck(before, after, *pids, **kw)
        self.assertEqual((out, code), ([], 1), err)
        self.assertIn(reason, err)

    # discovery

    def test_list_leaves_ambiguous_services_out(self):
        self.assertEqual(self.sweep(SECOND, "--kill-list")[0].split(), ["91001", "91005"])

    def test_grouped_output_agrees_with_the_list(self):
        out = self.sweep(SECOND)[0]
        pids = [w for line in out.splitlines() if "suggested pids" in line for w in line.split()[2:]]
        self.assertEqual(pids, ["91001", "91005"], out)
        self.assertIn("review-only", out)
        self.assertIn("Suggested (orphan or cwd-gone): 2", out)

    def test_each_marks_only_ambiguous_rows(self):
        lines = self.sweep(SECOND, "--each")[0].splitlines()
        marked = [row.split()[0] for row in lines if "review-only" in row and "ppid" in row]
        self.assertEqual(marked, ["91002", "91003"])

    def test_deleted_cwd_is_suggested_even_with_a_live_parent(self):
        out = self.sweep([proc(91006, ppid=42, cwd="/gone")], "--kill-list", gone=("/gone",))[0]
        self.assertEqual(out.split(), ["91006"])

    def test_two_servers_from_the_guide(self):
        pair = [proc(91001, ppid=42, cwd="/gone", args="workerd config.capnp"),
                proc(91002, ppid=42, ports=(5022,), args="python3 -m http.server")]
        gone = ("/gone",)
        self.assertEqual(self.sweep(pair, "--kill-list", gone=gone)[0].split(), ["91001"])
        out, err, code = self.recheck(pair, pair, 91001, 91002, gone_before=gone, gone_after=gone)
        self.assertEqual((out, code), (["91001"], 1))
        self.assertIn("skip 91002:", err)

    def test_unreadable_cwd_diagnostic_is_not_a_deleted_project(self):
        denied = "/proc/91001/cwd (readlink: Permission denied)"
        rows = [proc(91001, cwd=denied)]
        self.assertEqual(self.sweep(rows, "--kill-list", gone=(denied,))[0].split(), [])
        self.skipped("unverifiable", rows, rows, 91001, gone_before=(denied,), gone_after=(denied,))

    # recheck: selection

    def test_only_the_approved_unchanged_process_survives(self):
        self.assertEqual(self.recheck([APPROVED], SECOND, 91001), (["91001"], "", 0))

    def test_unselected_rows_stay_out_when_the_snapshot_holds_them(self):
        self.assertEqual(self.recheck(SECOND, SECOND, 91001)[0], ["91001"])

    def test_ineligible_rows_are_skipped_even_when_selected(self):
        out, err, code = self.recheck(SECOND, SECOND, 91001, 91002, 91003, 91004)
        self.assertEqual((out, code), (["91001"], 1))
        for pid in (91002, 91003, 91004):
            self.assertIn(f"skip {pid}:", err)

    def test_pid_absent_from_the_snapshot(self):
        self.skipped("not in the snapshot", [APPROVED], SECOND, 91005)

    def test_recheck_needs_an_explicit_selection(self):
        out, _, code = self.recheck([APPROVED], [APPROVED])
        self.assertEqual((out, code), ([], 2))

    # recheck: identity

    def test_vanished(self):
        self.skipped("no longer listening", [APPROVED], SECOND[1:], 91001)
        self.skipped("no longer listening", [APPROVED], [], 91001)

    def test_reused_pid_on_the_same_port(self):
        self.skipped("changed: start", [APPROVED], [proc(91001, start="Sun Dec 20 10:05:00 2026")], 91001)

    def test_any_changed_field(self):
        for field, now in (("uid", proc(91001, uid="0")), ("args", proc(91001, args="node other")),
                           ("cwd", proc(91001, cwd="/other")), ("ports", proc(91001, ports=(5099,))),
                           ("ppid", proc(91001, ppid=42))):
            with self.subTest(field):
                self.skipped(f"changed: {field}", [APPROVED], [now], 91001)

    def test_unknown_cwd_now(self):
        self.skipped("unverifiable", [APPROVED], [proc(91001, cwd=None)], 91001)

    def test_snapshot_without_a_start_time(self):
        self.skipped("unverifiable", [APPROVED], [APPROVED], 91001,
                     edit=lambda s: s["processes"][0].pop("start"))

    def test_deleted_directory_came_back(self):
        self.skipped("changed: cwd_gone", [APPROVED], [APPROVED], 91001, gone_before=("/project",))

    def test_recheck_uses_the_port_floor_of_the_snapshot(self):
        low = proc(91001, ports=(80, 5021))
        self.assertEqual(self.recheck([low], [low], 91001, flags=("--min-port", "1"))[0], ["91001"])


if __name__ == "__main__":
    unittest.main()

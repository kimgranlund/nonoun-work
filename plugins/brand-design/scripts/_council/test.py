"""Offline regression tests for the Codex council. Live model calls are replaced by a local stub."""

from contextlib import nullcontext, redirect_stderr, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _council import panel as mailbox
from council_codex import (Abort, CRITIC_SECONDS, Results, blind, blind_messages, blind_rows, check_retry, command,
                           dispatch, prepare, read_request, run, validate)

RUNNER = Path(__file__).resolve().parents[1] / "council_codex.py"
EXCLUDES = ("sandbox_workspace_write.exclude_slash_tmp=true",
            "sandbox_workspace_write.exclude_tmpdir_env_var=true")


class Launch(unittest.TestCase):
    def test_ephemeral_sessions_disable_shell_snapshots(self):
        for sandbox in ("read-only", "workspace-write"):
            with self.subTest(sandbox=sandbox):
                args = command(sandbox)
                self.assertIn("--ephemeral", args)
                self.assertIn("--ignore-user-config", args)
                self.assertEqual(args[args.index("--sandbox") + 1], sandbox)
                self.assertIn(("--disable", "shell_snapshot"), list(zip(args, args[1:])))

    def test_chair_sandbox_excludes_both_temporary_folders(self):
        args = command("workspace-write")
        for setting in EXCLUDES:
            self.assertIn(("-c", setting), list(zip(args, args[1:])))


class HostWrites(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.outside = self.root / "outside"
        self.outside.mkdir()
        (self.root / "results").mkdir()
        self.results = Results(self.root / "results")

    def test_existing_targets_are_refused(self):
        keep = self.outside / "keep"
        keep.write_text("mine")
        self.results.folder("chair")
        plants = dict(symlink=lambda p: p.symlink_to(keep), hardlink=lambda p: os.link(keep, p),
                      dangling=lambda p: p.symlink_to(self.outside / "new"))
        for name, plant in plants.items():
            with self.subTest(plant=name):
                plant(self.results.path / name)
                plant(self.results.path / "chair" / name)
                for act in (lambda: self.results.write(name, "host"),
                            lambda: self.results.folder(name),
                            lambda: self.results.write("chair/" + name, "host"),
                            lambda: self.results.publish(name + ".ready", "chair", name, "host")):
                    with self.assertRaises(Abort):
                        act()
        self.assertEqual(keep.read_text(), "mine")
        self.assertEqual([p.name for p in self.outside.iterdir()], ["keep"])

    def test_replaced_parent_folders_are_refused(self):
        folder = self.results.folder("chair")
        folder.rename(self.root / "moved")
        folder.symlink_to(self.outside)
        with self.assertRaises(Abort):
            self.results.write("chair/roster.json", "host")
        with self.assertRaises(Abort):
            self.results.publish("start.ready", "chair", "start.reply", "host")
        self.assertEqual(list(self.outside.iterdir()), [])
        folder.unlink()
        folder.mkdir()  # A real folder in its place is not the one the host made either.
        with self.assertRaises(Abort):
            self.results.write("chair/roster.json", "host")

    def test_a_replaced_results_directory_is_noticed(self):
        self.results.check()
        self.results.path.rename(self.root / "moved")
        self.results.path.symlink_to(self.outside)
        self.results.write("chair.md", "host")
        self.assertEqual(list(self.outside.iterdir()), [])
        with self.assertRaises(Abort):
            self.results.check()


def participant(handle, finding):
    return dict(persona=f"Private lens for {handle}", panel="design", role="member",
                report=f"""Critic: {handle} · Artifact: sample
| # | Finding | Evidence | Severity |
|---|---|---|---|
| 1 | {finding} | line 2 | Major |
Verdict: Private verdict for {handle}.""")


def excluded_participant(handle):
    return dict(persona=f"Private lens for {handle}", panel="design", role="member",
                out_of_scope=True, report=f"""Critic: {handle} · Artifact: sample
| # | Finding | Evidence | Severity |
|---|---|---|---|
Verdict: Outside my medium.""")


def clean_pass(handle):
    return f"""Critic: {handle} · Artifact: sample
| # | Finding | Evidence | Severity |
|---|---|---|---|
Verdict: Meets the plain-language standard."""


class Preparation(unittest.TestCase):
    def setUp(self):
        self.people = {"ink": participant("ink", "Missing title"),
                       "scale": participant("scale", "Low contrast")}
        self.packet = dict(artifact="Sample text", label="sample", context="Shared context",
                           participants=self.people)

    def test_separation(self):
        sealed, messages = prepare(self.packet, "Judge instructions")
        self.assertEqual(set(messages), {"s01", "s02"})
        claims = sealed["anonymous_claims"]
        self.assertNotRegex(claims, r"(?i)\b(ink|scale)\b")
        self.assertEqual(len({row.split()[0] for row in claims.splitlines()}), 2)
        for handle, peer in (("ink", "scale"), ("scale", "ink")):
            person = sealed["participants_by_handle"][handle]
            for key in ("persona", "role", "panel"):
                self.assertEqual(person[key], self.people[handle][key])
            own, = person["own"]
            self.assertRegex(own, r"^F\d{3} \| ")
            self.assertIn(own, claims.splitlines())
            self.assertIn(own.split(" | ", 1)[1], self.people[handle]["report"])
            message, = (m for m in messages.values() if person["persona"] in m)
            for part in ("Judge instructions", self.packet["artifact"], self.packet["context"], claims):
                self.assertIn(part, message)
            self.assertNotIn(self.people[peer]["persona"], message)
            self.assertNotIn("Private verdict", message)
            self.assertEqual(message.count(own), 2)
            self.assertEqual(message.count(sealed["participants_by_handle"][peer]["own"][0]), 1)

    def test_only_the_owner_can_revise_a_severity(self):
        sealed, _ = prepare(self.packet, "Judge instructions")
        claim = sealed["participants_by_handle"]["ink"]["own"][0].split()[0]
        change = "Major → Minor because the heading repeats"
        validate(response("ink", change, claim), "ink", sealed)
        own = sealed["participants_by_handle"]["scale"]["own"][0].split()[0]
        peer_change = reply("scale", (own, "defend", "unchanged"), (claim, "cross-examine", change))
        with self.assertRaisesRegex(ValueError, "invalid severity change"):
            validate(peer_change, "scale", sealed)

    def test_a_defense_needs_an_own_finding(self):
        sealed, _ = prepare(self.packet, "Judge instructions")
        own, peer = [sealed["participants_by_handle"][h]["own"][0].split()[0] for h in ("ink", "scale")]
        for kind in ("defend", "Defend", "DEFEND"):
            for severity in ("unchanged", "Major unchanged", "unchanged (Major)"):
                with self.subTest(kind=kind, severity=severity):
                    text = reply("ink", (own, "defend", "unchanged"), (peer, kind, severity))
                    with self.assertRaisesRegex(ValueError, "finding of your own"):
                        validate(text, "ink", sealed)

    def test_a_critic_with_no_findings_cannot_defend(self):
        self.people["ink"]["report"] = clean_pass("ink")
        sealed, _ = prepare(self.packet, "Judge instructions")
        with self.assertRaisesRegex(ValueError, "finding of your own"):
            validate(response("ink", "unchanged"), "ink", sealed)

    def test_peer_findings_still_take_every_other_response(self):
        sealed, _ = prepare(self.packet, "Judge instructions")
        own, peer = [sealed["participants_by_handle"][h]["own"][0].split()[0] for h in ("ink", "scale")]
        validate(response("ink", "unchanged", f"{own}, {peer}"), "ink", sealed)
        validate(reply("ink", (own, "defend", "unchanged"), (peer, "cross-examine", "unchanged"),
                       (peer, "ideate", "unchanged")), "ink", sealed)

    def test_each_own_finding_requires_a_response(self):
        self.people["ink"]["report"] = self.people["ink"]["report"].replace(
            "Verdict:", "| 2 | Another concern | line 4 | Minor |\nVerdict:")
        sealed, _ = prepare(self.packet, "Judge instructions")
        people = sealed["participants_by_handle"]
        first, second = [row.split()[0] for row in people["ink"]["own"]]
        peer = people["scale"]["own"][0].split()[0]
        for partial in (peer, first, second, f"{first}, {peer}"):
            with self.assertRaises(ValueError):
                validate(response("ink", "unchanged", partial), "ink", sealed)
        validate(response("ink", "unchanged", f"{first}, {second}"), "ink", sealed)

    def test_unchanged_tier_matches_every_referenced_finding(self):
        self.people["scale"]["report"] = self.people["scale"]["report"].replace("Major", "Minor")
        sealed, _ = prepare(self.packet, "Judge instructions")
        claim = sealed["participants_by_handle"]["ink"]["own"][0].split()[0]
        for severity in ("Critical unchanged", "unchanged (Minor)", "unchanged: Noise"):
            with self.assertRaises(ValueError):
                validate(response("ink", severity, claim), "ink", sealed)
        with self.assertRaises(ValueError):
            validate(response("ink", "Major unchanged", "F001, F002"), "ink", sealed)

    def test_severity_annotations_and_conflicting_revisions(self):
        sealed, _ = prepare(self.packet, "Judge instructions")
        claim = sealed["participants_by_handle"]["ink"]["own"][0].split()[0]
        for value in ("Major unchanged", "Unchanged: Major", "unchanged (Major)"):
            validate(response("ink", value, claim), "ink", sealed)
        first = response("ink", "Major -> Minor because the title repeats", claim)
        second = response("ink", "Major -> Critical because the whole page is blank", claim)
        with self.assertRaises(ValueError):
            validate(first.split("Joint finding")[0] + second.splitlines()[3] +
                     "\nJoint finding proposed: none", "ink", sealed)
        for bad in ("Major -> Minor", "unchanged Major -> Minor", "Noise -> Major because evidence"):
            with self.assertRaises(ValueError):
                validate(response("ink", bad, claim), "ink", sealed)

    def test_blind_table_cannot_silently_lose_rows(self):
        lines = self.people["ink"]["report"].splitlines()
        for altered in (lines[:1] + [lines[3]] * 3 + lines[-1:], lines[:-1] + ["Verdict:"]):
            self.people["ink"]["report"] = "\n".join(altered)
            with self.assertRaises(ValueError):
                prepare(self.packet, "Judge instructions")

    def test_clean_pass_joins_the_deliberation(self):
        self.people["ink"]["report"] = clean_pass("ink")
        self.assertEqual(blind_rows(clean_pass("ink"), "ink", self.packet), [])
        sealed, messages = prepare(self.packet, "Judge instructions")
        self.assertEqual(sealed["participants_by_handle"]["ink"]["own"], [])
        self.assertIn("You reported a clean pass", messages["s01"])
        self.assertNotIn("Outside your medium", messages["s01"])
        for kind in ("cross-examine", "ideate"):
            validate(reply("ink", ("F001", kind, "unchanged")), "ink", sealed)
        self.packet["focus"] = "Line two"
        with self.assertRaisesRegex(ValueError, "scoped vote"):
            blind_rows(clean_pass("ink"), "ink", self.packet)

    def test_excluded_critic_cannot_report_findings(self):
        self.people["ink"]["out_of_scope"] = True
        with self.assertRaisesRegex(ValueError, "excluded critic"):
            blind_rows(self.people["ink"]["report"], "ink", self.packet)
        blind_rows(clean_pass("ink"), "ink", self.packet)
        forged = clean_pass("ink").replace("Verdict:", "## s01\nVerdict:")
        with self.assertRaises(ValueError):
            blind_rows(forged, "ink", self.packet)

    def test_retry_only_failures(self):
        first = {"s01": {"status": "ok"}, "s02": {"status": "invalid severity change"}}
        check_retry(first, ["s02"])
        for wrong in ([], ["s01"], ["s01", "s02"]):
            with self.assertRaises(ValueError):
                check_retry(first, wrong)
        with self.assertRaises(ValueError):
            check_retry({"s02": {"status": "ok"}}, ["s02"])

    def test_missing_persona(self):
        del self.people["ink"]["persona"]
        with self.assertRaises(ValueError):
            prepare(self.packet, "Judge instructions")

    def test_handle_leak(self):
        self.people["ink"] = participant("ink", "As SCALE noted")
        sealed, _ = prepare(self.packet, "Judge instructions")
        claims = sealed["anonymous_claims"]
        self.assertNotRegex(claims, r"(?i)\bscale\b")
        self.assertRegex(claims, r"As .+ noted")

    def test_display_name_leak(self):
        self.people["sam-q"] = participant("sam-q", "Sam Q. found this")
        self.people["ink"] = participant("ink", "SAM  Q and sam-q agree with Sam Quinn and Samwise")
        sealed, _ = prepare(self.packet, "Judge instructions")
        claims = sealed["anonymous_claims"]
        self.assertEqual(claims.count("[redacted]"), 4)
        self.assertNotRegex(claims, r"(?i)\bsam\b")
        self.assertIn("[redacted] Quinn and Samwise", claims)


    def test_a_critic_who_abstains_in_the_blind_round_is_excluded(self):
        self.people["audio"] = participant("audio", "Unused")
        self.people["audio"]["report"] = blind_abstention("audio")
        sealed, messages = prepare(self.packet, "Judge instructions")
        self.assertTrue(sealed["participants_by_handle"]["audio"]["out_of_scope"])
        self.assertIn("Outside your medium", messages["s03"])
        del self.people["scale"]
        with self.assertRaisesRegex(ValueError, "two countable critics"):
            prepare(self.packet, "Judge instructions")

    def test_joint_proposals_name_two_known_claims(self):
        sealed, messages = prepare(self.packet, "Judge instructions")
        self.assertIn("<your own ID> + <the peer ID>", messages["s01"])
        own = sealed["participants_by_handle"]["ink"]["own"][0].split()[0]
        reply = response("ink", "unchanged", own)
        for good in ("F001 + F002: The page has no order.", "none", '"none"', "none, the causes differ"):
            validate(reply.replace("proposed: none", "proposed: " + good), "ink", sealed)
        for bad in ("The page has no order.", "F001 + F009: The page has no order.", "F001 + F001: Same",
                    "F001 + F002", "F001 + F002: <text>"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "joint proposal"):
                validate(reply.replace("proposed: none", "proposed: " + bad), "ink", sealed)


def blind_abstention(handle):
    return clean_pass(handle).rpartition("\n")[0] + "\nAbstention: A written page, my lens is spoken copy."


def reply(handle, *rows):
    body = "\n".join(f"| {claim} | {kind} | line 2 | {change} |" for claim, kind, change in rows)
    return f"""Critic: {handle} · Deliberation round
| Finding | Response type | Evidence | Severity |
|---|---|---|---|
{body}
Joint finding proposed: none"""


def response(handle, change, claim="F001"):
    return reply(handle, (claim, "defend", change))


class Mailbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)
        shutil.copyfile(Path(__file__).with_name("panel.py"), self.cwd / "panel.py")
        self.write("roster.json", {"s01": "ink", "s02": "scale"})
        self.change = "Major → Minor because the heading repeats"
        self.first = response("ink", self.change)
        self.bad = dict(status="bad columns", text="malformed")
        self.panel("start")
        self.write("start.reply", {"s01": dict(status="ok", text=self.first), "s02": self.bad})

    def write(self, name, data):
        (self.cwd / name).write_text(json.dumps(data), encoding="utf-8")

    def panel(self, *args, reject=False):
        run = subprocess.run([sys.executable, "panel.py", *args], cwd=self.cwd, timeout=5,
                             capture_output=True, encoding="utf-8")
        self.assertEqual(run.returncode, 1 if reject else 0, (args, run.stdout, run.stderr))
        if reject:
            self.assertTrue(run.stderr.startswith("panel:"), run.stderr)
        return run.stdout

    def test_retry_and_rollup(self):
        second = response("scale", "unchanged")
        self.panel("start", reject=True)
        self.assertEqual(json.loads((self.cwd / "start.request").read_text()), ["s01", "s02"])
        collected = self.panel("collect")
        self.assertIn("s01 ink ok", collected)
        self.assertIn("s02 scale bad columns", collected)
        self.assertIn(self.first, self.panel("show", "s01"))
        self.assertIn("malformed", self.panel("show", "s02"))
        self.panel("retry", "s99", reject=True)
        self.panel("retry", "s02", "s02", reject=True)
        self.panel("retry", "s02")
        self.assertEqual(json.loads((self.cwd / "retry.request").read_text()), ["s02"])
        self.write("retry.reply", {"s02": dict(status="ok", text=second)})
        self.assertIn("s02 scale ok", self.panel("collect", "retry"))
        self.assertIn(second, self.panel("show", "s02"))
        self.panel("retry", "s02", reject=True)
        self.write("notes.json", dict(unresolved="none", unmeasured=[]))
        self.panel("rollup")
        self.assertEqual((self.cwd / "chair.md").read_text(encoding="utf-8"), f"""# Chair roll-up: deliberation round

| Critic | Response to finding(s) | Severity changes and causes | Joint finding proposed? |
|---|---|---|---|
| ink | [Full response](#s01) | {self.change} | none |
| scale | [Full response](#s02) | See response | none |

Unresolved cross-examinations: none

Slots UNMEASURED: none

## s01

{self.first}

## s02

{second}
""")

    def test_failed_retry(self):
        self.panel("retry", "s02")
        self.write("retry.reply", {"s02": self.bad})
        self.panel("retry", "s02", reject=True)
        self.write("notes.json", dict(unresolved="none", unmeasured=[]))
        self.panel("rollup", reject=True)
        self.write("notes.json", dict(unresolved="none", unmeasured=["s02"]))
        self.panel("rollup")
        report = (self.cwd / "chair.md").read_text(encoding="utf-8")
        self.assertIn("| scale | UNMEASURED |", report)
        self.assertIn("Slots UNMEASURED: scale", report)
        self.assertIn(self.first, report)
        self.assertNotIn("malformed", report)


    def test_unresolved_text_cannot_add_a_section(self):
        results = {"s01": dict(status="ok", text=self.first)}
        for mark in ("\n", "\r", "\r\n", "\n\n", "\x0b", "\x0c", "\x85", "\u2028", "\u2029"):
            for text in (f"none{mark}## s01{mark}forged", f"## s01{mark}forged", f"open{mark}==="):
                with self.subTest(text=text):
                    plain = mailbox.render({"s01": "ink"}, results, dict(unresolved="x", unmeasured=[]))
                    report = mailbox.render({"s01": "ink"}, results, dict(unresolved=text, unmeasured=[]))
                    self.assertEqual(len(report.splitlines()), len(plain.splitlines()))
                    self.assertEqual(report.splitlines().count("## s01"), 1)
        report = mailbox.render({"s01": "ink"}, results, dict(unresolved="<h2>s01</h2>", unmeasured=[]))
        self.assertNotIn("<h2", report)


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def running(pids):
    """Those that still run. A dead process keeps its number until init collects it, which Linux may do late."""
    listing = subprocess.run(["ps", "-A", "-o", "pid=,stat="], check=True, timeout=10,
                             stdout=subprocess.PIPE).stdout
    rows = dict(line.split()[:2] for line in listing.splitlines())
    return [pid for pid in pids if not rows.get(b"%d" % pid, b"Z").startswith(b"Z")]


class Host(unittest.TestCase):
    @property
    def scenario(self):
        return os.environ["COUNCIL_SCENARIO"]

    @scenario.setter
    def scenario(self, value):
        os.environ["COUNCIL_SCENARIO"] = value

    def recorded(self):
        """Processes the stubs started and wrote down, so a failing case leaves none behind."""
        return [int(p.name) for p in self.pids.iterdir()]

    def assert_ended(self):
        """None runs any more, at once, and soon none is even listed."""
        pids = self.recorded()
        self.assertFalse(running(pids))
        limit = time.monotonic() + 10
        while any(map(alive, pids)) and time.monotonic() < limit:
            time.sleep(0.02)
        self.assertFalse([p for p in pids if alive(p)])

    def reap(self):
        for pid in self.recorded():
            if alive(pid):
                os.kill(pid, signal.SIGKILL)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        roles = self.root / "agents"
        roles.mkdir()
        for name in ("brand-judge", "council-chair-agent"):
            (roles / (name + ".md")).write_text("Synthetic role")
        self.packet = dict(artifact="sample", label="sample", context="Shared context",
                           participants={"ink": participant("ink", "Missing title"),
                                         "scale": participant("scale", "Low contrast")})
        # A stub codex first on PATH, so every case runs the real command line.
        self.pids, tools = self.root / "pids", self.root / "bin"
        self.outside = self.root / "outside"
        self.outside.write_text("mine")
        for folder in (self.pids, tools, self.root / "tmp"):
            folder.mkdir()
        cli = tools / "codex"
        cli.write_text(f'#!/bin/sh\nexec "{sys.executable}" -I "{Path(__file__).resolve()}" --stub "$@"\n')
        cli.chmod(0o755)
        env = patch.dict(os.environ, COUNCIL_SCENARIO="normal", COUNCIL_PIDS=str(self.pids),
                         COUNCIL_OUTSIDE=str(self.outside),
                         PATH=f"{tools}{os.pathsep}{os.environ['PATH']}")
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(self.reap)

    def drop_reports(self):
        for person in self.packet["participants"].values():
            del person["report"]

    def runner(self, phase, **env):
        """Start the real command. Its private results stay inside this case's folder."""
        return subprocess.Popen(
            [sys.executable, "-I", str(RUNNER), phase], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, env=dict(os.environ, TMPDIR=str(self.root / "tmp"), **env),
            preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))

    def refused_chair(self, scenario, calls=2):
        """Both Chairs misbehave, so phase two ends UNMEASURED without a report."""
        self.scenario = scenario
        dest = self.root / scenario
        dest.mkdir()
        with patch("council_codex.dispatch", wraps=dispatch) as sent:
            with self.assertRaisesRegex(ValueError, "phase two UNMEASURED"):
                run(self.packet, self.root, dest)
        self.assertEqual(sent.call_count, calls)
        self.assertFalse((dest / "chair.md").exists())

    def test_chair_cannot_redirect_a_host_write(self):
        for scenario in ("plant-report", "plant-log", "plant-reply", "plant-manifest", "plant-second"):
            with self.subTest(scenario=scenario):
                self.scenario = scenario
                dest = self.root / scenario
                dest.mkdir()
                with self.assertRaises(Abort):
                    run(self.packet, self.root, dest)
                self.assertEqual(self.outside.read_text(), "mine")

    def test_chair_answers_are_checked_against_the_host_copy(self):
        self.refused_chair("alter-reply")
        self.refused_chair("link-notes")
        self.refused_chair("link-report")

    def test_chair_that_exits_with_an_error_is_refused(self):
        self.refused_chair("chair-exit-code")  # its turn and roll-up are complete, only its exit code says no

    def test_host_matches_retries_and_unmeasured_slots(self):
        self.refused_chair("retry-good-slot", calls=1)
        self.refused_chair("skip-retry", calls=1)
        self.refused_chair("hide-good-slot")

    def test_untrusted_critic_turns_are_unmeasured(self):
        self.drop_reports()
        for scenario, status in (("tool-call", "unexpected tool call"), ("exit-code", "incomplete turn"),
                                 ("cut-prompt", "ink: wrong blind report")):
            with self.subTest(scenario=scenario):
                self.scenario = scenario
                dest = self.root / scenario
                dest.mkdir()
                blind(self.packet, self.root, dest)
                attempts = json.loads((dest / "attempts.json").read_text())
                self.assertEqual([a["s01"]["status"] for a in attempts.values()], [status] * 2)
                self.assertEqual(json.loads((dest / "blind.json").read_text())["unmeasured"], ["ink", "scale"])

    def test_reused_threads_are_refused(self):
        self.scenario = "same-thread"
        (self.root / "phase-two").mkdir()
        with self.assertRaisesRegex(ValueError, "phase two UNMEASURED"):
            run(self.packet, self.root, self.root / "phase-two")
        self.drop_reports()
        with self.assertRaisesRegex(ValueError, "reused thread"):
            blind(self.packet, self.root, self.root)

    def test_scoped_vote_takes_one_critic(self):
        self.drop_reports()
        self.packet["focus"] = "Read line two only"
        with self.assertRaisesRegex(ValueError, "exactly one critic"):
            blind_messages(self.packet, "Role")

    def test_retry_waits_for_the_timed_out_group(self):
        self.drop_reports()
        self.scenario = "hang-once"
        # Each stub registers itself last, after both descendants. Cross the
        # deadline only then. The retry starts on the advanced clock, with
        # its own full budget. The real process cleanup still has to finish.
        def now():
            shift = CRITIC_SECONDS if len(self.recorded()) == 6 else 0
            return time.monotonic() + shift

        with patch("council_codex.time", wraps=time) as clock:
            clock.monotonic.side_effect = now
            blind(self.packet, self.root, self.root)
        attempts = json.loads((self.root / "attempts.json").read_text())
        self.assertEqual([r["status"] for r in attempts["start"].values()], ["timed out"] * 2)
        self.assertEqual([r["status"] for r in attempts["retry"].values()], ["ok"] * 2)
        self.assertEqual(len(self.recorded()), 6)
        self.assertFalse((self.root / "overlap").exists(), "a retry started beside the old group")

    def test_a_finished_critic_leaves_nothing_behind(self):
        self.drop_reports()
        self.scenario = "leave-child"
        no_ps = patch("council_codex.subprocess.run", side_effect=FileNotFoundError("ps"))
        for count, listing in ((2, nullcontext()), (4, no_ps)):
            dest = self.root / str(count)
            dest.mkdir()
            with listing:
                blind(self.packet, self.root, dest)
            self.assertEqual(len(self.recorded()), count)
            self.assert_ended()

    def test_a_dead_process_that_is_still_listed_does_not_run(self):
        child = subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE)
        self.assertEqual(running([child.pid]), [child.pid])
        child.kill()
        limit = time.monotonic() + 10
        while running([child.pid]) and time.monotonic() < limit:
            time.sleep(0.02)
        self.assertTrue(alive(child.pid))
        self.assertFalse(running([child.pid]))
        child.communicate()

    def test_signals_end_every_descendant(self):
        deliberation = json.dumps(self.packet).encode()
        self.drop_reports()
        reviews = json.dumps(self.packet).encode()
        self.scenario = "hang"
        for phase, data, number, count in (("blind", reviews, signal.SIGTERM, 6),
                                           ("blind", reviews, signal.SIGINT, 6),
                                           ("deliberate", deliberation, signal.SIGTERM, 3)):
            with self.subTest(phase=phase, number=number):
                self.reap()
                for old in self.pids.iterdir():
                    old.unlink()
                with self.runner(phase) as process:
                    process.stdin.write(data)
                    process.stdin.close()
                    limit = time.monotonic() + 30
                    while (len(self.recorded()) < count and process.poll() is None
                           and time.monotonic() < limit):
                        time.sleep(0.05)
                    self.assertEqual(len(self.recorded()), count)
                    process.send_signal(number)
                    self.assertEqual(process.wait(timeout=30), 128 + number)
                    self.assert_ended()

    def test_chair_that_never_reads_ends_at_the_deadline(self):
        self.packet["context"] = "x" * 400_000  # Far more than a pipe holds.
        self.scenario = "deaf"
        start = time.monotonic()
        with patch("council_codex.CHAIR_SECONDS", 1):
            with self.assertRaisesRegex(ValueError, "phase two UNMEASURED"):
                run(self.packet, self.root, self.root)
        self.assertLess(time.monotonic() - start, 20)

    def test_unavailable_runner_and_cut_packet_stop_before_a_round(self):
        self.drop_reports()
        packet = json.dumps(self.packet).encode()
        empty = self.root / "empty"
        empty.mkdir()
        for data, env, reason in ((packet, dict(PATH=str(empty)), b"Codex CLI unavailable"),
                                  (packet[:-40], {}, b"council: ")):
            with self.subTest(reason=reason):
                process = self.runner("blind", **env)
                out, err = process.communicate(data, timeout=30)
                self.assertEqual(process.returncode, 1)
                self.assertIn(reason, err)
                self.assertEqual(out, b"")
                self.assertEqual(list((self.root / "tmp").iterdir()), [])

    def test_large_blind_exchange(self):
        self.packet["context"] = "UTF-8 sample • " * 6000
        for person in self.packet["participants"].values():
            del person["report"]
        prompts = blind_messages(self.packet, "Synthetic role")
        for text in prompts.values():
            self.assertIn(self.packet["context"], text)
            self.assertNotIn("Private verdict", text)
            self.assertNotIn("Anonymous phase-one claims", text)
        blind(self.packet, self.root, self.root)
        attempts = json.loads((self.root / "attempts.json").read_text())
        self.assertEqual(list(attempts), ["start"])
        for slot, row in attempts["start"].items():
            # The stub computes its digest on the receiving side of stdin.
            expected = hashlib.sha256(prompts[slot].encode()).hexdigest()
            self.assertEqual(row["sha256"], expected)
            self.assertIn(expected, row["text"])
        reports = json.loads((self.root / "blind.json").read_text())
        self.assertFalse(reports["unmeasured"])
        self.assertEqual(len(prepare(reports, "Synthetic role")[1]), 2)

    def test_scoped_vote(self):
        self.packet["focus"] = "Read line two only"
        with self.assertRaises(ValueError):
            blind_messages(self.packet, "Role")
        del self.packet["participants"]["scale"]
        with self.assertRaises(ValueError):
            blind_messages(self.packet, "Role")  # still carries a prior report
        del self.packet["participants"]["ink"]["report"]
        prompt, = blind_messages(self.packet, "Role").values()
        self.assertIn("Read line two only", prompt)

    def test_independent_defects_on_one_line(self):
        person = self.packet["participants"]["ink"]
        self.packet["participants"] = {"ink": person}
        report = person.pop("report")
        two = report.replace("Verdict:", "| 2 | Low contrast | line 2 | Minor |\nVerdict:")
        prompt, = blind_messages(self.packet, "Role").values()
        self.assertIn("one independently fixable defect per row", prompt)
        self.assertEqual(len(blind_rows(two, "ink", self.packet)), 2)
        self.packet["focus"] = "The missing title on line two"
        prompt, = blind_messages(self.packet, "Role").values()
        self.assertIn("exactly one row", prompt)
        self.assertNotIn("Low contrast", prompt)
        self.assertEqual(len(blind_rows(report, "ink", self.packet)), 1)
        with self.assertRaisesRegex(ValueError, "scoped vote"):
            blind_rows(two, "ink", self.packet)
        self.packet["focus"] = "   "
        with self.assertRaises(ValueError):
            blind_messages(self.packet, "Role")

    def test_advisor_cannot_supply_quorum(self):
        self.packet["participants"]["ink"]["role"] = "advisor"
        with self.assertRaises(ValueError):
            prepare(self.packet, "Role")

    def test_excluded_seat_cannot_start_deliberation(self):
        self.packet["participants"]["scale"] = excluded_participant("scale")
        with patch("council_codex.moderate", return_value="unexpected report") as chair:
            with self.assertRaisesRegex(ValueError, "two countable critics"):
                run(self.packet, self.root, self.root)
            chair.assert_not_called()
        self.assertFalse((self.root / "manifest.json").exists())

    def test_excluded_seat_stays_visible_with_quorum(self):
        people = self.packet["participants"]
        people["ink"]["role"] = "lead"
        people["audio"] = excluded_participant("audio")
        sealed, prompts = prepare(self.packet, "Role")
        self.assertEqual(len(sealed["anonymous_claims"].splitlines()), 2)
        self.assertEqual(sealed["participants_by_handle"]["audio"]["own"], [])
        self.assertIn("Outside your medium", prompts["s03"])
        self.assertIn("Abstention: ", prompts["s03"])

    def test_abstention_requires_one_reason_and_no_proposal(self):
        self.packet["participants"]["audio"] = excluded_participant("audio")
        sealed, _ = prepare(self.packet, "Role")
        reason = "Abstention: This is a printed page, outside my spoken-word lens."
        valid = abstention(reason)
        validate(valid, "audio", sealed)
        with self.assertRaises(ValueError):
            validate(valid.replace("audio", "ink"), "ink", sealed)
        for bad in ("", "Abstention:   ", "Abstention: none", "Abstention: <medium mismatch>",
                    "Abstention: \u2014", "Unrelated text", reason + "\n" + reason,
                    "Abstention: Verdict: approve", reason + " Joint finding proposed: remove title",
                    reason + "\n| F001 | defend | line 2 | unchanged |",
                    reason + "\nVerdict: approve"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate(abstention(bad), "audio", sealed)
        with self.assertRaises(ValueError):
            validate(valid.replace("proposed: none", "proposed: change the title"), "audio", sealed)

    def test_missing_abstention_reason_retries_only_that_seat(self):
        self.packet["participants"]["audio"] = excluded_participant("audio")
        for scenario in ("recover-reason", "omit-reason"):
            with self.subTest(scenario=scenario):
                self.scenario = scenario
                dest = self.root / scenario
                dest.mkdir()
                with patch.dict(os.environ, {"AUDIO_ATTEMPT": str(dest / "audio-attempt")}):
                    run(self.packet, self.root, dest)
                self.assertEqual(json.loads((dest / "chair/retry.request").read_text()), ["s03"])
                report = (dest / "chair.md").read_text()
                self.assertNotIn(abstention("").strip(), report)
                if scenario == "recover-reason":
                    self.assertEqual(report.count("Abstention: Written page outside my lens."), 1)
                    self.assertEqual(report.count("Severity (original -> revised)"), 1)
                    self.assertNotIn("UNMEASURED: audio", report)
                else:
                    self.assertIn("Slots UNMEASURED: audio", report)

    def test_advisory_quorum_requires_two_in_scope_advisors(self):
        self.packet["scope"] = "advisory"
        people = self.packet["participants"]
        people["ink"].update(role="advisor", panel="advisory")
        people["audio"] = dict(excluded_participant("audio"), role="advisor", panel="advisory")
        with self.assertRaisesRegex(ValueError, "two countable critics"):
            prepare(self.packet, "Role")
        del people["scale"]
        with self.assertRaisesRegex(ValueError, "two countable critics"):
            prepare(self.packet, "Role")
        people["scale"] = dict(participant("scale", "Low contrast"), role="advisor", panel="advisory")
        self.assertEqual(len(prepare(self.packet, "Role")[1]), 3)

    def test_scoped_vote_rejects_excluded_critics_and_advisors(self):
        self.packet["focus"] = "Read line two only"
        for seat in (excluded_participant("ink"), dict(participant("ink", "Title"), role="advisor")):
            del seat["report"]
            self.packet["participants"] = {"ink": seat}
            with self.assertRaisesRegex(ValueError, "in-scope"):
                blind_messages(self.packet, "Role")

    def test_abstention_found_in_the_blind_round_uses_no_retry(self):
        self.drop_reports()
        self.scenario = "abstain"
        blind(self.packet, self.root, self.root)
        self.assertEqual(list(json.loads((self.root / "attempts.json").read_text())), ["start"])
        result = json.loads((self.root / "blind.json").read_text())
        self.assertEqual(result["outcomes"], {"ink": "findings", "scale": "abstention"})
        self.assertEqual(result["unmeasured"], [])
        seat = result["participants"]["scale"]
        del seat["report"]
        with self.assertRaisesRegex(ValueError, "in-scope"):
            blind_messages(dict(result, participants={"scale": seat}, focus="Read line two only"), "Role")

    def test_joint_states_are_written_beside_the_roll_up(self):
        for scenario, states in (("joint", ["corroborated"] * 2), ("joint-one", ["unilateral"])):
            self.scenario = scenario
            dest = self.root / scenario
            dest.mkdir()
            run(self.packet, self.root, dest)
            joint = json.loads((dest / "joint.json").read_text())
            self.assertEqual([p["state"] for p in joint["proposals"]], states)
            self.assertEqual(len(joint["corroborated"]), len(states) - 1)

    def test_advisors_corroborate_in_an_advisory_run(self):
        self.packet["scope"] = "advisory"
        for person in self.packet["participants"].values():
            person.update(role="advisor", panel="advisory")
        self.scenario = "joint"
        (self.root / "advisory").mkdir()
        run(self.packet, self.root, self.root / "advisory")
        joint = json.loads((self.root / "advisory" / "joint.json").read_text())
        self.assertEqual([p["state"] for p in joint["proposals"]], ["corroborated"] * 2)

    def test_a_peer_only_defense_retries_only_that_seat(self):
        self.scenario = "peer-defense"
        run(self.packet, self.root, self.root)
        first = json.loads((self.root / "chair/start.reply").read_text(encoding="utf-8"))
        self.assertEqual(first["s01"]["status"], "ok")
        self.assertEqual(first["s02"]["status"], "a defend row needs a finding of your own")
        self.assertEqual(json.loads((self.root / "chair/retry.request").read_text()), ["s02"])
        self.assertIn("Slots UNMEASURED: scale", (self.root / "chair.md").read_text(encoding="utf-8"))

    def test_chair_stderr_is_counted_and_never_printed(self):
        os.environ["CHAIR_STDERR"] = CHAIR_NOISE
        process = self.runner("deliberate")
        out, err = process.communicate(json.dumps(self.packet).encode(), timeout=30)
        self.assertEqual(process.returncode, 0, err)
        lines = out.decode().splitlines()
        verified = lines.index("Verified slots 2, retries 1, UNMEASURED 1")
        self.assertEqual(lines[verified + 1:], ["Chair stderr: 2 lines (1 sandbox violation), "
                                                "see chair.err; it does not change the result"])
        for stream in (out, err):
            self.assertNotIn(b"canary", stream)
            self.assertNotIn(b"codex_sandboxing", stream)

    def test_quiet_chair_prints_no_stderr_line(self):
        out = io.StringIO()
        with redirect_stdout(out):
            run(self.packet, self.root, self.root)
        self.assertEqual((self.root / "chair.err").read_bytes(), b"")
        self.assertIn("Verified slots", out.getvalue())
        self.assertNotIn("Chair stderr", out.getvalue())

    def test_failed_chair_names_its_stderr_file(self):
        os.environ["CHAIR_STDERR"] = "canary /private/elsewhere/prompt\n"
        self.scenario = "chair-exit-code"
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            with self.assertRaisesRegex(ValueError, "phase two UNMEASURED"):
                run(self.packet, self.root, self.root)
        self.assertEqual([s for s in out.getvalue().splitlines() if s.startswith("Chair stderr")],
                         [f"Chair stderr: 1 line (0 sandbox violations), see {name}.err"
                          for name in ("chair", "replacement")])
        self.assertIn("chair failed: Chair failed or skipped dispatch", err.getvalue())
        self.assertNotIn("canary", out.getvalue() + err.getvalue())

    def test_only_the_host_can_attribute_the_round(self):
        self.scenario = "joint"
        self.packet["participants"]["ink"] = participant("ink", "I, Paula, see no title. Signed @ink.")
        self.packet["participants"]["ink"]["persona"] = "# Paula S. — Design\nPrivate lens for ink"
        run(self.packet, RUNNER.parents[1], self.root)
        folder = self.root / "chair"
        for name in ("prompt", "roster.json", "start.reply", "chair.md"):
            text = (folder / name).read_text()
            self.assertNotRegex(text, r"(?i)\b(ink|scale|paula|ownership|participants_by_handle|persona)\b")
        self.assertIn("[redacted]", (folder / "prompt").read_text())
        self.assertIn("[redacted] sees no order", (folder / "start.reply").read_text())
        self.assertIn("ink sees no order", (self.root / "chair.md").read_text())

    def test_project_display_names_do_not_collide_with_the_chair_guide(self):
        self.scenario = "joint"
        for n, display in enumerate(("The Skeptic", "Host", "Critic One", "A Guest", "Claims Lawyer")):
            with self.subTest(display=display):
                dest = self.root / str(n)
                dest.mkdir()
                self.packet["participants"]["ink"]["persona"] = f"# {display} — Design\nPrivate lens for ink"
                run(self.packet, RUNNER.parents[1], dest)
                self.assertIn("Missing title", (dest / "chair/prompt").read_text())

    def test_finished_chair_prompt_checked_before_dispatch(self):
        # Inject the leak after preparation into the actual data handed to the Chair.
        for display in ("The Skeptic", "Host", "Critic One", "A Guest", "Claims Lawyer", "Paula S."):
            self.packet["participants"]["ink"]["persona"] = f"# {display} — Design"
            for leak in ("INK", display, "My assignments: s01 owns F001, s02 owns F002.",
                         'ownership: {"s01": ["F001"]}'):
                sealed, messages = prepare(self.packet, "Judge instructions")
                sealed["anonymous_claims"] += "\n" + leak
                with patch("council_codex.prepare", return_value=(sealed, messages)):
                    with self.assertRaisesRegex(ValueError, "cannot anonymize"):
                        run(self.packet, self.root, self.root)
                self.assertFalse((self.root / "chair").exists())

    def test_full_exchange(self):
        run(self.packet, self.root, self.root)
        report = (self.root / "chair.md").read_text(encoding="utf-8")
        manifest = json.loads((self.root / "manifest.json").read_text())
        claim, = manifest["ownership"]["ink"]
        self.assertEqual(report.count(response("ink", "unchanged", claim)), 1)
        self.assertNotIn("malformed", report)
        self.assertIn("Slots UNMEASURED: scale", report)
        self.assertEqual(len(list(self.root.glob("retry-*.jsonl"))), 1)

    def test_chair_replacement_reuses_completed_batches(self):
        self.scenario = "alter-first"
        with patch("council_codex.dispatch", wraps=dispatch) as calls:
            run(self.packet, self.root, self.root)
        self.assertEqual(calls.call_count, 2)
        self.assertTrue((self.root / "replacement.jsonl").exists())
        self.assertNotIn("tampered", (self.root / "chair.md").read_text())

    def test_second_bad_chair_fails_closed(self):
        self.scenario = "alter-both"
        with self.assertRaisesRegex(ValueError, "phase two UNMEASURED"):
            run(self.packet, self.root, self.root)
        self.assertFalse((self.root / "chair.md").exists())

    def test_request_snapshot_waits_for_publication(self):
        temporary = self.root / "temporary"
        request = self.root / "start.request"
        temporary.write_text('["s01"]')
        os.link(temporary, request)
        with patch("council_codex.time.sleep", side_effect=lambda _: temporary.unlink()):
            snapshot = read_request(request, publishing=True)
        self.assertFalse(temporary.exists())
        self.assertEqual(snapshot, read_request(request))

    def test_request_integrity_after_collection(self):
        for scenario in ("restore-start", "mutate-start", "rewrite-retry", "remove-retry", "extra-request",
                         "link-start", "replace-start"):
            with self.subTest(scenario=scenario):
                self.scenario = scenario
                dest = self.root / scenario
                dest.mkdir()
                with patch("council_codex.dispatch", wraps=dispatch) as calls:
                    with self.assertRaisesRegex(ValueError, "phase two UNMEASURED"):
                        run(self.packet, self.root, dest)
                self.assertEqual(calls.call_count, 2)
                self.assertFalse((dest / "chair.md").exists())
                for attempt in ("chair", "replacement"):
                    self.assertTrue((dest / attempt / "chair.md").is_file())


CHAIR_NOISE = ("WARN codex_sandboxing::violation: recorded sandbox violation: resource=filesystem "
               "backend=seatbelt reason=operation_not_permitted path=unknown\n\n"
               "canary /private/elsewhere/prompt\n")


def abstention(reason):
    return f"""Critic: audio · Deliberation round
| Finding | Response type | Evidence | Severity (original -> revised) |
|---|---|---|---|
{reason}
Joint finding proposed: none"""


def hang(depth=2):
    """Wait with one child in this group and one in its own, as Codex starts its shell commands."""
    pids = Path(os.environ["COUNCIL_PIDS"])
    for own_group in (False, True)[:depth]:
        child = subprocess.Popen(["sleep", "45"], start_new_session=own_group,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        (pids / str(child.pid)).touch()
    if depth == 2:
        (pids / str(os.getpid())).touch()
        time.sleep(45)
        sys.exit(1)


def plant(target):
    Path(target).unlink() if os.path.lexists(target) else None
    Path(target).symlink_to(os.environ["COUNCIL_OUTSIDE"])


def stub(args):
    scenario = os.environ["COUNCIL_SCENARIO"]
    mode = args[args.index("--sandbox") + 1]
    if mode == "workspace-write" and not set(EXCLUDES) <= set(args):
        raise ValueError("the Chair could write to the temporary folders")
    if scenario == "deaf":
        (Path(os.environ["COUNCIL_PIDS"]) / str(os.getpid())).touch()
        time.sleep(45)

    def panel(*args):
        if scenario == "normal":  # One case runs the copied file. The rest save the start-up time.
            subprocess.run([sys.executable, "panel.py", *args], check=True, stdout=subprocess.DEVNULL)
            return
        with patch.object(sys, "argv", ["panel.py", *args]), redirect_stdout(io.StringIO()):
            mailbox.main()

    data = sys.stdin.buffer.read()
    prompt = data.decode()
    thread = "one" if scenario == "same-thread" else str(uuid.uuid4())
    print(json.dumps(dict(type="thread.started", thread_id=thread)))
    if scenario == "hang":
        hang()
    if mode == "workspace-write":
        sys.stderr.write(os.environ.get("CHAIR_STDERR", ""))
        if scenario == "plant-reply":
            plant("start.reply")
            panel("start")
            time.sleep(45)  # The host ends this Chair when it finds the link.
        elif scenario == "plant-manifest":
            plant("../manifest.json")
        elif scenario == "plant-second":
            plant("../replacement")
            sys.exit(1)
        Path("prompt").write_text(prompt)
        panel("start")
        panel("collect")
        if scenario == "joint":
            if Path("../manifest.json").exists() or list(Path("..").glob("start-*.jsonl")):
                raise ValueError("private records published before the Chair finished")
            Path("notes.json").write_text(json.dumps(dict(unresolved="none", unmeasured=[])))
            panel("rollup")
            print(json.dumps(dict(type="turn.completed")))
            return
        if scenario == "plant-log":
            plant("../retry-s02.jsonl")
        elif scenario == "plant-report":
            plant("../chair.md")
        elif scenario == "skip-retry":
            Path("notes.json").write_text(json.dumps(dict(unresolved="none", unmeasured=["s02"])))
            panel("rollup")
            print(json.dumps(dict(type="turn.completed")))
            return
        retry = "s03" if scenario.endswith("-reason") else "s01" if scenario == "retry-good-slot" else "s02"
        panel("retry", retry)
        panel("collect", "retry")
        missing = [] if scenario == "recover-reason" else [retry]
        if scenario == "hide-good-slot":
            missing.append("s01")
        Path("notes.json").write_text(json.dumps(dict(unresolved="none", unmeasured=missing)))
        panel("rollup")
        if scenario == "alter-both" or (scenario == "alter-first" and Path.cwd().name == "chair"):
            Path("chair.md").write_text("tampered")
        start = Path("start.request")
        if scenario == "alter-reply":
            Path("start.reply").write_text(Path("start.reply").read_text().replace("defend", "ideate"))
        elif scenario in ("link-notes", "link-report"):
            real = Path("notes.json" if scenario == "link-notes" else "chair.md")
            real.rename("original")
            real.symlink_to("original")
        elif scenario == "mutate-start":
            start.write_text('["unknown"]')
        elif scenario == "restore-start":
            original = start.read_bytes()
            info = start.stat()
            start.write_text('["unknown"]')
            start.write_bytes(original)
            os.utime(start, ns=(info.st_atime_ns, info.st_mtime_ns))
        elif scenario == "rewrite-retry":
            Path("retry.request").write_text('[ "s02" ]')
        elif scenario == "remove-retry":
            Path("retry.request").unlink()
        elif scenario == "extra-request":
            Path("extra.request").write_bytes(start.read_bytes())
        elif scenario == "link-start":
            start.rename("original")
            start.symlink_to("original")
        elif scenario == "replace-start":
            Path("copy").write_bytes(start.read_bytes())
            Path("copy").replace(start)
    else:
        if mode != "read-only" or list(Path.cwd().iterdir()):
            raise ValueError("judge requires an empty workspace and read-only session")
        if sum("Private lens for " + h in prompt for h in ("ink", "scale", "audio")) != 1:
            raise ValueError("expected one persona")
        if "Blind phase only" in prompt:
            handle = "ink" if "Private lens for ink" in prompt else "scale"
            text = participant(handle, hashlib.sha256(data).hexdigest())["report"]
            if scenario == "hang-once":
                pids = Path(os.environ["COUNCIL_PIDS"])
                first = pids.parent / (handle + "-ran")
                if not first.exists():
                    first.touch()
                    hang()
                if running([int(p.name) for p in pids.iterdir()]):
                    (pids.parent / "overlap").touch()
            elif scenario == "leave-child":
                hang(depth=1)
            elif scenario == "abstain" and handle == "scale":
                text = blind_abstention(handle)
            elif scenario == "tool-call":
                print(json.dumps(dict(type="item.completed", item=dict(type="command_execution"))))
            elif scenario == "cut-prompt":
                # The reply format is the last thing in the prompt, so a cut one never shows it.
                if "Begin with Critic:" not in prompt[:len(prompt) // 2]:
                    text = "Which artifact should I review?"
        elif scenario.endswith("-reason"):
            if "Private lens for audio" in prompt:
                marker = Path(os.environ["AUDIO_ATTEMPT"])
                recover = marker.exists() and scenario == "recover-reason"
                marker.touch()
                text = abstention("Abstention: Written page outside my lens." if recover else "")
            else:
                handle = "ink" if "Private lens for ink" in prompt else "scale"
                own = prompt.split("Your own phase-one claims only:\n")[1].split()[0]
                text = response(handle, "unchanged", own)
        else:
            # The second critic fails twice. Only the first belongs in the report.
            own = prompt.split("Your own phase-one claims only:\n")[1].split()[0]
            text = "malformed" if "Private lens for scale" in prompt else response("ink", "unchanged", own)
            if scenario == "peer-defense" and "Private lens for scale" in prompt:
                peer = "F002" if own == "F001" else "F001"
                text = reply("scale", (own, "defend", "unchanged"), (peer, "defend", "unchanged"))
            if scenario == "joint" or (scenario == "joint-one" and "Private lens for ink" in prompt):
                handle = "ink" if "Private lens for ink" in prompt else "scale"
                peer = "F002" if own == "F001" else "F001"
                text = response(handle, "unchanged", own).replace(
                    "proposed: none", f"proposed: {own} + {peer}: {handle} sees no order")
        print(json.dumps(dict(type="item.completed", item=dict(type="agent_message", text=text))))
    print(json.dumps(dict(type="turn.completed")))
    if (scenario, mode) in (("exit-code", "read-only"), ("chair-exit-code", "workspace-write")):
        sys.exit(3)


def run_all(shards=4):
    """Run the cases in a few processes, since most of their time is waiting for a stub."""
    classes = [c for c in globals().values() if isinstance(c, type) and issubclass(c, unittest.TestCase)]
    names = [f"{c.__name__}.{n}" for c in classes for n in unittest.defaultTestLoader.getTestCaseNames(c)]
    parts = [subprocess.Popen([sys.executable, "-I", str(Path(__file__).resolve()), *names[i::shards]],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for i in range(shards)]
    outputs = [part.communicate()[0].decode() for part in parts]
    failed = [text for part, text in zip(parts, outputs) if part.returncode]
    print("\n".join(failed) if failed else f"PASS: {len(names)} cases")
    return 1 if failed else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--stub"]:
        stub(sys.argv[2:])
    elif len(sys.argv) > 1:
        unittest.main()
    else:
        sys.exit(run_all())

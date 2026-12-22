"""Offline regression tests for the Codex council. Live model calls are replaced by a local stub."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from council_codex import (blind, blind_messages, blind_rows, check_retry, command, dispatch,
                                prepare, read_request, run, validate)


class Launch(unittest.TestCase):
    def test_ephemeral_sessions_disable_shell_snapshots(self):
        for sandbox in ("read-only", "workspace-write"):
            with self.subTest(sandbox=sandbox):
                args = command(sandbox)
                self.assertIn("--ephemeral", args)
                self.assertIn("--ignore-user-config", args)
                self.assertEqual(args[args.index("--sandbox") + 1], sandbox)
                self.assertIn(("--disable", "shell_snapshot"), list(zip(args, args[1:])))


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
        with self.assertRaises(ValueError):
            validate(response("scale", change, claim), "scale", sealed)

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
        self.people["ink"] = participant("ink", "SAM  Q and sam-q agree with Sam Quinn")
        sealed, _ = prepare(self.packet, "Judge instructions")
        claims = sealed["anonymous_claims"]
        self.assertEqual(claims.count("[redacted]"), 3)
        self.assertIn("Sam Quinn", claims)


def response(handle, change, claim="F001"):
    return f"""Critic: {handle} · Deliberation round
| Finding | Response type | Evidence | Severity |
|---|---|---|---|
| {claim} | defend | line 2 | {change} |
Joint finding proposed: none"""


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
        self.assertEqual((self.cwd / "chair.md").read_text(encoding="utf-8"), f"""# Chair roll-up — deliberation round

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


class Host(unittest.TestCase):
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
        self.scenario = "normal"
        stub_cli = [sys.executable, "-I", str(Path(__file__).resolve()), "--stub"]
        cli = patch("council_codex.command", lambda mode: [*stub_cli, mode, self.scenario])
        cli.start()
        self.addCleanup(cli.stop)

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
                    "Abstention: —", "Unrelated text", reason + "\n" + reason,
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


def abstention(reason):
    return f"""Critic: audio · Deliberation round
| Finding | Response type | Evidence | Severity (original -> revised) |
|---|---|---|---|
{reason}
Joint finding proposed: none"""


def stub(mode, scenario):
    def panel(*args):
        subprocess.run([sys.executable, "panel.py", *args], check=True, stdout=subprocess.DEVNULL)

    data = sys.stdin.buffer.read()
    prompt = data.decode()
    print(json.dumps(dict(type="thread.started", thread_id=str(uuid.uuid4()))))
    if mode == "workspace-write":
        panel("start")
        panel("collect")
        retry = "s03" if scenario.endswith("-reason") else "s02"
        panel("retry", retry)
        panel("collect", "retry")
        missing = [] if scenario == "recover-reason" else [retry]
        Path("notes.json").write_text(json.dumps(dict(unresolved="none", unmeasured=missing)))
        panel("rollup")
        if scenario == "alter-both" or (scenario == "alter-first" and Path.cwd().name == "chair"):
            Path("chair.md").write_text("tampered")
        start = Path("start.request")
        if scenario == "mutate-start":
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
        print(json.dumps(dict(type="item.completed", item=dict(type="agent_message", text=text))))
    print(json.dumps(dict(type="turn.completed")))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--stub"]:
        stub(sys.argv[2], sys.argv[3])
    else:
        unittest.main()

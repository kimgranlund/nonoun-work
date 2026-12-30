"""Fixtures for council_check.py: blind outcomes, joint proposals and a project's own collector."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _council import collector
from council_check import anonymize, match_joints, tally, third_voters

SCRIPT = Path(__file__).resolve().parents[1] / "council_check.py"


def reply(handle, last, *rows):
    table = "".join(f"| {n} | {row} | line {n} | Major |\n" for n, row in enumerate(rows, 1))
    return (f"Critic: {handle} · Artifact: sample\n| # | Finding | Evidence | Severity |\n"
            f"|---|---|---|---|\n{table}{last}")


FINDS = "Verdict: It needs work."
ABSTAINS = "Abstention: This is a written page and my lens is spoken copy."


def seat(report, role="member", panel="voice", **more):
    return dict(role=role, panel=panel, report=report, **more)


def packet(**people):
    return dict(label="sample", participants=people)


class Outcomes(unittest.TestCase):
    def test_one_critic_on_two_media_a_clean_pass_and_no_verdict(self):
        spoken = reply("ear", FINDS, "The line cannot be said in one breath")
        cases = (("spoken", spoken, "findings", False), ("written", reply("ear", ABSTAINS), "abstention", False),
                 ("clean", reply("ear", "Verdict: Every line reads aloud."), "clean pass", False),
                 ("no verdict", spoken.rpartition("\n")[0], "failed", True))
        for name, text, outcome, retried in cases:
            with self.subTest(name=name):
                result = tally(packet(ear=seat(text)))
                self.assertEqual(result["outcomes"]["ear"], outcome)
                self.assertEqual(result["retry"], ["ear"] if retried else [])
                self.assertEqual(result["counted"], ["ear"] if outcome in ("findings", "clean pass") else [])

    def test_malformed_abstentions_fail(self):
        for text in (reply("ear", ABSTAINS, "A finding as well"), reply("ear", "Abstention: none"),
                     reply("ear", ABSTAINS + "\n" + FINDS), None, ""):
            with self.subTest(text=text):
                self.assertEqual(tally(packet(ear=seat(text)))["outcomes"]["ear"], "failed")

    def test_a_declared_exclusion_is_an_abstention(self):
        result = tally(packet(ear=seat(reply("ear", "Verdict: Outside my medium."), out_of_scope=True)))
        self.assertEqual((result["outcomes"]["ear"], result["counted"]), ("abstention", []))

    def test_one_substantive_critic_and_one_abstention_miss_the_minimum(self):
        people = dict(ink=seat(reply("ink", FINDS, "No title")), ear=seat(reply("ear", ABSTAINS)))
        self.assertFalse(tally(packet(**people))["meets_minimum"])
        people["ear"] = seat(reply("ear", "Verdict: Every line reads aloud."))
        self.assertTrue(tally(packet(**people))["meets_minimum"])

    def test_an_advisory_seat_never_counts(self):
        people = dict(ink=seat(reply("ink", FINDS, "No title")),
                      guide=seat(reply("guide", FINDS, "No price"), role="advisor", panel="advisory"))
        result = tally(packet(**people))
        self.assertEqual((result["counted"], result["meets_minimum"]), (["ink"], False))

    def test_the_third_voter_is_a_counted_critic_of_the_same_panel(self):
        people = {h: seat(reply(h, FINDS, "No title")) for h in ("ink", "scale", "third", "elsewhere", "guide")}
        people["elsewhere"]["panel"] = "design"
        people["guide"].update(role="advisor")  # Same panel text, so only the role excludes it.
        people["ear"] = seat(reply("ear", ABSTAINS))
        people["lost"] = seat("")
        self.assertEqual(third_voters(packet(**people), ["ink", "scale"]), ["third"])
        self.assertEqual(third_voters(packet(**people), ["ink", "elsewhere"]), [])
        self.assertEqual(third_voters(packet(**people), ["ink", "ear"]), [])

    def test_a_group_or_joining_word_is_not_a_shared_panel(self):
        people = {h: seat(reply(h, FINDS, "No title")) for h in ("ink", "scale", "third")}
        people["ink"]["panel"], people["scale"]["panel"] = "voice and full", "design and full"
        people["third"]["panel"] = "strategy and full"
        self.assertEqual(third_voters(packet(**people), ["ink", "scale"]), [])
        with self.assertRaisesRegex(ValueError, "advisors do not vote"):
            third_voters(dict(packet(**people), scope="advisory"), ["ink", "scale"])

    def test_a_scoped_vote_is_one_row(self):
        for text, outcome in ((reply("ear", FINDS, "One"), "findings"), (reply("ear", FINDS), "failed"),
                              (reply("ear", ABSTAINS), "failed"), (reply("ear", ABSTAINS, "One"), "failed")):
            result = tally(dict(packet(ear=seat(text)), focus="Line one"))
            self.assertEqual(result["outcomes"]["ear"], outcome)

    def test_claims_hide_names_and_keep_ownership_apart(self):
        people = dict(ink=seat(reply("ink", FINDS, "No title", "As scale said")),
                      scale=seat(reply("scale", FINDS, "No price")))
        claims, ownership = anonymize(packet(**people))
        self.assertEqual([c.split(" | ")[0] for c in claims], ["F001", "F002", "F003"])
        self.assertNotRegex("\n".join(claims), r"\b(?:ink|scale)\b")
        owned = {c.split(" | ")[1]: next(h for h, ids in ownership.items() if c.split(" | ")[0] in ids)
                 for c in claims}
        self.assertEqual(owned, {"No title": "ink", "As [redacted] said": "ink", "No price": "scale"})


def joint(*values):
    return "Critic: x · Deliberation round\n" + "\n".join("Joint finding proposed: " + v for v in values)


class Joints(unittest.TestCase):
    people = dict(ink=seat("", "lead"), scale=seat(""), third=seat(""), guide=seat("", "advisor", "advisory"),
                  sage=seat("", "advisor", "advisory"))
    ownership = dict(ink=["F1", "F4"], scale=["F2", "F5"], third=["F3"], guide=["F6"], sage=["F7"])

    def states(self, advisory=False, **replies):
        result = match_joints(self.people, self.ownership, {h: joint(*([v] if isinstance(v, str) else v))
                                                           for h, v in replies.items()}, advisory)
        return {p["by"]: p["state"] for p in result["proposals"]}, result["corroborated"]

    def test_reciprocal_match(self):
        states, pairs = self.states(ink="F1 + F2: Nothing can flex", scale="F2 + F1: The system is rigid")
        self.assertEqual(states, dict(ink="corroborated", scale="corroborated"))
        self.assertEqual(pairs, [dict(claims=["F1", "F2"], moderator_must_confirm_agreement=True,
                                      conclusions=dict(ink="Nothing can flex", scale="The system is rigid"))])

    def test_unilateral_and_explicit_decline(self):
        for answer in ("none", '"none"', "none. The causes differ", "None, F1 + F2 are separate",
                       "none because the causes differ", "none \u2014 the causes differ"):
            states, pairs = self.states(ink="F1 + F2: Nothing can flex", scale=answer)
            self.assertEqual((states, pairs), (dict(ink="unilateral"), []))

    def test_own_rows_only(self):
        states, pairs = self.states(ink="F1 + F4: Nothing can flex", scale="F2 + F5: Nothing can flex")
        self.assertEqual((states, pairs), (dict(ink="unresolved", scale="unresolved"), []))

    def test_peer_rows_only(self):
        states, pairs = self.states(third="F1 + F2: Nothing can flex", ink="F1 + F2: Nothing can flex")
        self.assertEqual((states, pairs), (dict(third="unresolved", ink="unilateral"), []))

    def test_a_shared_theme_on_different_claims_never_matches(self):
        states, pairs = self.states(ink="F1 + F2: Nothing can flex", scale="F5 + F1: Nothing can flex")
        self.assertEqual((states, pairs), (dict(ink="unilateral", scale="unilateral"), []))

    def test_different_conclusions_on_one_pair_go_to_the_moderator(self):
        _, (pair,) = self.states(ink="F1 + F2: Too rigid", scale="F1 + F2: Too loose")
        self.assertEqual(pair["conclusions"], dict(ink="Too rigid", scale="Too loose"))
        self.assertTrue(pair["moderator_must_confirm_agreement"])

    def test_two_matches_for_one_claim(self):
        # One proposal each: only the pair that its other owner also named is corroborated.
        states, pairs = self.states(ink="F1 + F2: Rigid", scale="F2 + F1: Rigid", third="F3 + F1: Rigid")
        self.assertEqual(states, dict(ink="corroborated", scale="corroborated", third="unilateral"))
        self.assertEqual(len(pairs), 1)
        # A critic that names two pairs settles neither.
        states, pairs = self.states(ink=("F1 + F2: Rigid", "F1 + F3: Rigid"), scale="F2 + F1: Rigid",
                                    third="F3 + F1: Rigid")
        self.assertEqual((states, pairs), (dict.fromkeys(("ink", "scale", "third"), "unresolved"), []))

    def test_an_advisory_seat_corroborates_nothing(self):
        states, pairs = self.states(ink="F1 + F6: Rigid", guide="F6 + F1: Rigid")
        self.assertEqual((states, pairs), (dict(ink="unilateral", guide="unilateral"), []))

    def test_only_advisors_corroborate_in_an_advisory_run(self):
        pair = dict(guide="F6 + F7: Rigid", sage="F7 + F6: Rigid")
        states, pairs = self.states(advisory=True, **pair)
        self.assertEqual((states, len(pairs)), (dict(guide="corroborated", sage="corroborated"), 1))
        self.assertEqual(self.states(**pair), (dict(guide="unilateral", sage="unilateral"), []))
        states, pairs = self.states(advisory=True, ink="F1 + F6: Rigid", guide="F6 + F1: Rigid")
        self.assertEqual((states, pairs), (dict(ink="unilateral", guide="unilateral"), []))

    def test_free_text_and_unknown_claims_are_unresolved(self):
        states, _ = self.states(ink="Nothing can flex", scale="F2 + F9: Rigid", third="F3 + F9: Rigid", guide=())
        self.assertEqual(states, dict.fromkeys(("ink", "scale", "third", "guide"), "unresolved"))
        with self.assertRaisesRegex(ValueError, "two owners"):
            match_joints(self.people, dict(ink=["F1"], scale=["F1"]), {})


class CommandLine(unittest.TestCase):
    def call(self, command, data):
        run = subprocess.run([sys.executable, "-I", str(SCRIPT), command], input=json.dumps(data),
                             capture_output=True, encoding="utf-8", timeout=30)
        return run.returncode, run.stdout, run.stderr

    def test_anonymous_chair_dispatch(self):
        people = {"paula-s": seat(reply("paula-s", FINDS, "I, Paula S., see no title")),
                  "ink": seat(reply("ink", FINDS, "No price").replace("Major", "Minor"))}
        code, out, err = self.call("claims", packet(**people))
        self.assertEqual(code, 0, err)
        data = json.loads(out)
        for handle, tier in (("paula-s", "Major"), ("ink", "Minor")):
            claim, = data["ownership"][handle]
            row, = [c for c in data["claims"] if c.startswith(claim)]
            self.assertTrue(row.endswith(tier))
        data.update(participants=people, replies={"paula-s": "Critic: Paula S.\n@paula-s agrees", "ink": None})
        code, out, err = self.call("chair", data)
        self.assertEqual(code, 0, err)
        self.assertNotRegex(out, "(?i)paula|ink|ownership|participants")
        self.assertIn("[redacted] agrees", out)
        self.assertIn("UNMEASURED", out)
        for leak in ("Paula S.", "critic-paula-s.md", "participants_by_handle", "ownership", "s01 -> F001"):
            code, out, err = self.call("chair", dict(data, claims=data["claims"] + [leak]))
            self.assertEqual((code, out), (1, ""), leak)
            self.assertIn("cannot anonymize", err)

        for leak in ('participants_by_handle: {}', '{"s01": ["F001"]}'):
            data["replies"]["ink"] = "Critic: ink\n" + leak
            code, out, err = self.call("chair", data)
            self.assertEqual((code, out), (1, ""), leak)
            self.assertIn("private attribution", err)

    def test_short_signature_and_assignment_prose(self):
        people = {"paula-s": seat("", persona="# Paula S. — Design"), "ink": seat("")}
        data = dict(participants=people, claims=["F001 | Blurry | line 2 | Major"],
                    replies={"paula-s": "I, Paula, found the text blurry.", "ink": None})
        code, out, err = self.call("chair", data)
        self.assertEqual(code, 0, err)
        self.assertIn("I, [redacted], found the text blurry.", out)
        for leak in ("My assignments: s01 owns F001, s02 owns F002.", "F001 belongs to s01"):
            data["replies"]["ink"] = leak
            code, out, err = self.call("chair", data)
            self.assertEqual((code, out), (1, ""))
            self.assertIn("private attribution", err)

    def test_ordinary_words_and_capitalized_signatures(self):
        for handle, display, finding in (("mark-p", "Mark P.", "The mark is weak"),
                                         ("art-d", "Art D.", "The art direction lacks focus"),
                                         ("will-s", "Will S.", "This will not scale")):
            with self.subTest(handle=handle):
                signed = finding + ". Signed " + display.split()[0] + ", " + handle.title()
                people = {handle: seat(reply(handle, FINDS, signed), persona=f"# {display} — Design"),
                          "peer": seat(reply("peer", FINDS, "No title"))}
                claims, _ = anonymize(packet(**people))
                code, out, err = self.call("chair", dict(participants=people, claims=claims,
                                                         replies={handle: signed, "peer": None}))
                self.assertEqual(code, 0, err)
                self.assertEqual(out.count(finding + ". Signed [redacted], [redacted]"), 2)

    def test_project_names_are_checked_only_in_round_data(self):
        for display in ("The Skeptic", "Host", "Critic One", "A Guest", "Claims Lawyer"):
            with self.subTest(display=display):
                finding = "The art needs a stronger line"
                people = {"lens": seat(reply("lens", FINDS, finding), persona=f"# {display} — Design"),
                          "claims": seat(reply("claims", FINDS, "No title"))}
                claims, _ = anonymize(packet(**people))
                data = dict(participants=people, claims=claims, replies={"lens": finding, "claims": None})
                code, out, err = self.call("chair", data)
                self.assertEqual(code, 0, err)
                self.assertEqual(out.count(finding), 2)
                code, out, err = self.call("chair", dict(data, claims=claims + ["Signed " + display]))
                self.assertEqual((code, out), (1, ""))
                self.assertIn("critic name", err)

    def test_the_three_commands(self):
        people = {h: seat(reply(h, FINDS, "No title")) for h in ("ink", "scale", "third")}
        code, out, _ = self.call("outcomes", dict(packet(**people), contested=["ink", "scale"]))
        self.assertEqual((code, json.loads(out)["third_voters"]), (0, ["third"]))
        code, out, _ = self.call("claims", packet(**people))
        owned = json.loads(out)["ownership"]
        pair = f"{owned['ink'][0]} + {owned['scale'][0]}: Rigid"
        code, out, _ = self.call("joints", dict(participants=people, ownership=owned,
                                                replies=dict(ink=joint(pair), scale=joint(pair))))
        self.assertEqual((code, len(json.loads(out)["corroborated"])), (0, 1))
        advisors = {h: dict(p, role="advisor", panel="advisory") for h, p in people.items()}
        for scope, count in (("advisory", 1), ("full", 0)):
            code, out, _ = self.call("joints", dict(participants=advisors, ownership=owned, scope=scope,
                                                    replies=dict(ink=joint(pair), scale=joint(pair))))
            self.assertEqual((code, len(json.loads(out)["corroborated"])), (0, count))
        people.pop("third")
        people["ink"]["report"] = reply("ink", ABSTAINS)
        code, _, err = self.call("claims", packet(**people))
        self.assertEqual((code, err), (1, "council: need at least two countable critics\n"))

    def test_only_the_collector_takes_a_project_command(self):
        for arguments in (["collector"], ["collector", "--"], ["outcomes", "--", "true"]):
            with self.subTest(arguments=arguments):
                run = subprocess.run([sys.executable, "-I", str(SCRIPT), *arguments], input="{}",
                                     capture_output=True, encoding="utf-8", timeout=30)
                self.assertEqual(run.returncode, 2)


# The reader before T-1263, in short: the last line must be a verdict, whatever the medium.
DEMANDS_A_VERDICT = """
import re

def read_reply(text, handle, packet):
    lines = [s.strip() for s in text.splitlines() if s.strip()]
    if len(lines) < 4 or not re.fullmatch(r"Verdict: .+", lines[-1]):
        raise ValueError("no verdict")
    rows = lines[3:-1]
    excluded = packet["participants"][handle].get("out_of_scope", False)
    if excluded and rows or not all(re.fullmatch(r"\\| \\d+ \\|.*\\|.*\\|.*\\|", row) for row in rows):
        raise ValueError("bad rows")
    return "abstention" if excluded else "findings" if rows else "clean pass"
"""
CALLS_THE_SHARED_PARSER = f"""
import json, subprocess, sys

def read_reply(text, handle, packet):
    run = subprocess.run([sys.executable, "-I", {str(SCRIPT)!r}, "outcomes"], input=json.dumps(packet),
                         capture_output=True, encoding="utf-8", check=True)
    return json.loads(run.stdout)["outcomes"][handle]
"""
GUIDE = SCRIPT.parents[1] / "skills/check-brand-council/references/council-check.md"


class Collector(unittest.TestCase):
    def run_project(self, script, **files):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in dict(files, answer=script).items():
                (Path(folder) / f"{name}.py").write_text(text, encoding="utf-8")
            run = subprocess.run([sys.executable, "-I", str(SCRIPT), "collector", "--", sys.executable,
                                  str(Path(folder) / "answer.py")], capture_output=True, encoding="utf-8",
                                 timeout=120)
        return run.returncode, run.stdout.splitlines(), run.stderr

    def documented(self, wrapper):
        """Run the example of the guide as written, with `wrapper` as the project's own module."""
        example, = re.findall(r"```python\n(.*?)```", GUIDE.read_text(encoding="utf-8"), re.S)
        return self.run_project(example, council_wrapper=wrapper)

    def test_the_cases_are_what_their_names_say(self):
        outcomes = {name: tally(collector.packet(text, excluded))["outcomes"][collector.SEAT]
                    for name, text, excluded in collector.CASES}
        self.assertEqual(outcomes, {
            "spoken-only abstention": "abstention",
            "clean in-scope verdict": "clean pass",
            "verdict with one finding": "findings",
            "malformed: no footer": "failed",
            "malformed: empty verdict": "failed",
            "malformed: abstention without a reason": "failed",
            "malformed: abstention and verdict": "failed",
            "no reply": "failed",
            "abstention that carries a finding": "failed",
            "declared exclusion that carries a finding": "failed"})

    def test_a_collector_that_demands_a_verdict_fails_on_the_abstention_only(self):
        code, out, err = self.documented(DEMANDS_A_VERDICT)
        self.assertEqual((code, err), (1, ""))
        self.assertEqual(out, [
            "DIFFERENT spoken-only abstention: the collector says failed, council_check.py says abstention "
            "(an exclusion by medium, not missing evidence)",
            'DIFFERENT spoken-only abstention: the collector gives retry ["ear"], council_check.py gives []',
            "NOT COMPARED counted: the collector does not report it",
            "9 of 10 synthetic replies agree. No model was called."])

    def test_a_collector_that_calls_the_shared_parser_passes(self):
        code, out, err = self.documented(CALLS_THE_SHARED_PARSER)
        self.assertEqual((code, out[-1], err), (0, "10 of 10 synthetic replies agree. No model was called.", ""))
        self.assertEqual(collector.compare([sys.executable, "-I", str(SCRIPT), "outcomes"]), ([], []))

    def test_a_wrong_count_is_named(self):
        # The outcome is right, but the abstention still counts toward the minimum.
        code, out, _ = self.run_project(
            "import json, subprocess, sys\n"
            f"run = subprocess.run([sys.executable, '-I', {str(SCRIPT)!r}, 'outcomes'], stdin=sys.stdin,\n"
            "                     stdout=subprocess.PIPE, check=True)\n"
            "answer = json.loads(run.stdout)\n"
            "answer['counted'] += [h for h, o in answer['outcomes'].items() if o == 'abstention']\n"
            "print(json.dumps(answer))\n")
        self.assertEqual((code, out), (1, [
            'DIFFERENT spoken-only abstention: the collector gives counted ["ear"], council_check.py gives []',
            "9 of 10 synthetic replies agree. No model was called."]))

    def test_no_answer_is_a_difference(self):
        for script, reason in (("raise SystemExit('broken')", "no answer (exit 1: broken)"),
                               ("print('fine')", "no answer (its output is not one JSON object)"),
                               ("print('[]')", "no answer (no `outcomes` entry for seat ear)"),
                               ("print('{\"outcomes\": {}}')", "no answer (no `outcomes` entry for seat ear)")):
            with self.subTest(script=script):
                code, out, _ = self.run_project(script)
                self.assertEqual((code, out[-1]), (1, "0 of 10 synthetic replies agree. No model was called."))
                self.assertEqual(out[0], f"DIFFERENT spoken-only abstention: {reason}, "
                                         "council_check.py says abstention")
        differences, _ = collector.compare([str(SCRIPT.parent / "no-such-command")])
        self.assertEqual(len(differences), len(collector.CASES))

    def test_a_collector_that_hangs_is_a_difference(self):
        with mock.patch.object(collector, "SECONDS", 0.2):
            differences, _ = collector.compare([sys.executable, "-c", "import time; time.sleep(5)"])
        self.assertEqual(len(differences), len(collector.CASES))
        self.assertIn("no answer (", differences[0][1])
        self.assertIn("timed out", differences[0][1])

    def test_the_replies_follow_the_installed_judge(self):
        judge = (SCRIPT.parents[1] / "agents/brand-judge.md").read_text(encoding="utf-8")
        codex, excluded = collector.codex_prompt(), collector.codex_prompt(excluded=True)
        drift = collector.drift
        self.assertEqual(drift(judge, codex, excluded), [])
        blind, rest = judge.split("## Deliberation-round contract")
        for old, new in (("Verdict: <", "Conclusion: <"), ("`Abstention: <", "`Outside my lens: <"),
                         ("in place of the verdict", "after the verdict"), ("zero rows", "one empty row"),
                         ("own voice>\n", "own voice>\nConfidence: <low or high>\n")):
            with self.subTest(old=old):
                self.assertIn(old, blind)
                changed = blind.replace(old, new) + "## Deliberation-round contract" + rest
                self.assertEqual(len(drift(changed, codex, excluded)), 1)
        # The same words under another heading do not count.
        self.assertEqual(len(drift(judge.replace(collector.JUDGE_SECTION, "## Notes"), codex, excluded)),
                         len(collector.JUDGE_WORDS))
        for old in ("Abstention: ", "End with Verdict:", "Begin with Critic:"):
            with self.subTest(old=old):
                self.assertEqual(len(drift(judge, codex.replace(old, "Closing: "), excluded)), 1)
        for old in ("Abstention: ", "outside your lens", "in place of the verdict"):
            with self.subTest(excluded=old):
                self.assertEqual(len(drift(judge, codex, excluded.replace(old, "Closing: "))), 1)

    def test_the_command_refuses_stale_replies(self):
        with mock.patch.object(collector, "JUDGE_WORDS", ("Ruling: <text>",)):
            with self.assertRaisesRegex(ValueError, "no longer match the judge.*Ruling: <text>"):
                collector.main([sys.executable, "-I", str(SCRIPT), "outcomes"])


if __name__ == "__main__":
    unittest.main()

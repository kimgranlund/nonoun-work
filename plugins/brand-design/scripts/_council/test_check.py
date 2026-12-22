"""Fixtures for council_check.py: outcomes of blind replies and states of joint proposals."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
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


if __name__ == "__main__":
    unittest.main()

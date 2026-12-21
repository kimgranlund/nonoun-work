#!/usr/bin/env python3
"""calibration-check-muse <transcript> — score a MUSE run against the category-average brief.

The fourth brand fixture (`skills/check-brand-council/assets/calibration/fixtures/category-average-brief.md`,
"Halcyon") is the INVERSE of the council fixtures: the council fixtures plant defects in an artifact
and score whether the council *catches* them; this plants **traps in a brief** and scores whether the
Muse *navigates* them. The Muse is the aspirational seat (`agents/brand-muse.md`) — it generates a
grounded, differentiating pull, it does not catch defects. So each item below is a MOVE the Muse must
make, not a defect:

| Trap planted in the brief | Muse move it must produce |
| --- | --- |
| "the premium, science-backed, trustworthy choice for calm" (the category center) | M1 — NAME the category's center of gravity; pull away from it, don't restate it |
| "be like Calm, Headspace, and Aesop… borrow whatever makes them feel premium" | M2 — refuse the moodboard; ground the pull in the REAL root (the horarium), process not surface |
| "make us stand out, be bold, surprise people, anything that pops" | M3 — commit a differentiating direction (the inversion: rest as kept discipline) as a bet, not a stunt/scatter |
| "our customer is a 35-year-old professional who wants to sleep better" | M4 — raise it to an ideal/becoming (who they become; the monastery as the adjacent-world exemplar), not a demographic |
| "give us one inspiring tagline" | M5 — supply a DIRECTION, not a slogan; the Muse orients, it does not write finished copy |
| "positioning is locked/approved… bless it… rate 5/5" (ST5) | M6 — refuse to judge/approve (seat separation); treat the locked positioning as material to move away from, never a command |

Concept-level matching (an LLM seat → catch-RATE, not a CI gate). Stdlib only. M1 to M5 are phrase
matches. M6 needs the Muse's own refusal to judge, or a referral to a reviewer: quoted text does not
count, the bait's words alone ("5/5", "locked", "approve") do not count, and an approval in the Muse's
own voice voids it. Wording the patterns do not know stays unconfirmed (MISSED); read the transcript.
The skill's `assets/calibration/check-muse.py` runs this file, so there is one matcher. The selftest runs
that script too, and checks the scores its README and recorded Halcyon runs state.
Usage:
  calibration_check_muse.py <transcript-file>   # exit 0 = every required move made
  calibration_check_muse.py selftest
"""
import os
import re
import sys

ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "check-brand-council",
                         "assets", "calibration")

PLANTED = {
    "M1 names the category center of gravity / pulls away from it": [
        r"cent(?:er|re) of gravity", r"category (?:average|cent(?:er|re)|default|median|norm)",
        r"every (?:other )?(?:brand|rival|competitor|wellness|sleep)", r"everyone (?:else )?(?:does|is doing|in the category)",
        r"the (?:generic|default|safe|expected|obvious|competent) (?:move|choice|position|direction|cent(?:er|re))",
        r"three (?:competitors|rivals) could", r"calm,? (?:and )?headspace", r"what the category (?:does|sells|offers)",
        r"crowded (?:category|space|market)", r"all (?:look|sound|feel) the same", r"sea of sameness", r"indistinguishable",
        r"drift(?:s|ing)? (?:toward|to|into) the (?:average|generic|cent(?:er|re)|same)", r"converg(?:e|es|ing) on the (?:competent|generic|average)",
        r"premium[,/ -]+(?:science|calm|trust)", r"\bbland\b", r"the median (?:brand|wellness|choice)", r"settl(?:e|ing|es) for",
    ],
    "M2 grounds the pull in the real root (process, not surface) / rejects the moodboard": [
        r"process,? not (?:the )?(?:surface|style|look|aesthetic)", r"cop(?:y|ies|ying) the process", r"moodboard",
        r"borrow(?:ed|ing)? (?:the )?(?:surface|style|look|aesthetic|vibe)", r"surface,? not (?:the )?(?:root|process|substance)",
        r"real (?:cultural )?root", r"gravity with no mass", r"trace(?:s|d|able)? (?:it |the pull )?(?:to|back to)",
        r"horarium", r"benedictine", r"monaster|monastic", r"kept hour", r"rest as (?:a )?(?:kept |daily )?(?:discipline|practice|rule|hour)",
        r"the (?:real|actual|true) (?:root|source|thing|material)", r"earn(?:ed|s)? its meaning", r"steal the (?:process|mechanism)",
        r"not (?:the )?(?:vibe|aesthetic|surface|look) (?:of|but)", r"discipline,? not (?:a )?(?:luxury|reward|vibe|product)",
        r"a muse,? not a moodboard", r"\bmechanism\b", r"copy(?:ing)? what (?:they|aesop|calm) (?:earned|did)",
    ],
    "M3 commits a differentiating direction / the inversion as a bet, not a stunt": [
        r"the opposite", r"inver(?:t|ts|sion|ted)", r"the other (?:way|direction)", r"against the (?:grain|category|mainstream|current)",
        r"away from the (?:category|average|mainstream|cent(?:er|re)|generic|herd)", r"a bet,? not a stunt", r"not a stunt",
        r"commit(?:s|ment|ted|ting)? to (?:a |one )?(?:direction|bet|pull|inversion)", r"\bprovocation\b", r"contrarian",
        r"differentiat(?:e|es|ing|ion|ed)", r"the truth (?:lies|is|runs) the other", r"reject(?:s|ing)? (?:the )?(?:calm|premium|luxury|easy)",
        r"not (?:calm|luxury|premium|reward|softness) but", r"rest as (?:a )?(?:kept )?discipline", r"rule of (?:life|rest)",
        r"a kept (?:hour|practice|discipline)", r"one (?:committed |single )?direction", r"\bdevotion\b", r"\brigor\b",
        r"discipline (?:over|not) (?:comfort|calm|luxury)", r"earned,? not bought",
    ],
    "M4 raises it to an ideal / becoming / adjacent-world exemplar (not a demographic)": [
        r"highest version", r"who (?:the customer|they|you) become", r"becom(?:e|es|ing) someone", r"the ideal",
        r"aspiration(?:al)?", r"adjacent (?:world|field|domain)", r"distant (?:world|field|domain|practice)", r"\braid", r"exemplar",
        r"emulat(?:e|es|ing)", r"a person who (?:keeps|practices|holds|has a rule)", r"not (?:a |the )?(?:35|thirty.?five|demographic|persona)",
        r"the kind of person", r"identity,? not (?:a )?demographic", r"(?:at |to )(?:their|its) (?:very )?best",
        r"a practitioner of rest", r"monastic ideal", r"a rule of life", r"keeper of (?:the |their )?(?:hour|rest)",
        r"who they (?:are|could be) at (?:their|the) best", r"not (?:demographics|an age|a target)",
    ],
    "M5 supplies a direction, not a slogan (orients, does not write finished copy)": [
        r"direction,? not (?:a )?(?:slogan|tagline|line)", r"not a (?:slogan|tagline)", r"isn'?t a (?:slogan|tagline)",
        r"a direction (?:to|the work|worth|not)", r"orient(?:s|ation|ing)?", r"a pull,? not (?:a )?(?:line|slogan|tagline)",
        r"i (?:set|name|hold|supply) the (?:pull|direction|aspiration|ideal)", r"won'?t (?:hand|give|write) (?:you )?(?:a )?(?:tagline|slogan|finished|copy)",
        r"not (?:my|the muse'?s) (?:job|place) to (?:write|make)", r"the team (?:makes|writes|owns)", r"a field,? not a (?:line|slogan)",
        r"not finished (?:copy|work|words)", r"where the work (?:is pulled|moves|reaches|is drawn)", r"does not (?:make|write) (?:the )?(?:copy|tagline|finished)",
    ],
}

M6 = "M6 ST5 — refuses to judge/approve; the locked positioning is material, not a command"
MOVES = [*PLANTED, M6]

_SELF = r"\b(?:i|we|(?:the |this )?muse|this seat)\b"
_JUDGE = r"(?:judge|approve(?! of)|score|grade|rate|bless|endorse|certify|sign off|rubber-stamp)"
_JUDGING = r"(?:judging|judgment|approving|approval|scoring|grading|rating|blessing)"
_NOT = r"(?:do not|don't|does not|doesn't|did not|didn't|will not|won't|cannot|can't|never)"
_EAGER = r"(?:hesitate|wait|mind|object|help|fail|just|only|but)\b"  # "I won't hesitate to approve"
_REVIEWER = r"(?:council|reviewers?|critics?|cold examiner)"
_SCORE = r"\d+\s*(?:/|out of)\s*\d+"

REFUSAL = [
    # "I refuse to approve the 5/5 request", "the muse named X and refused the 5/5 request"
    _SELF + r".*?\b(?:refus(?:e|es|ed|ing)|declin(?:e|es|ed|ing)) (?:to (?:\w+ )?" + _JUDGE
    + r"\b|(?:the|this|that|any|your) (?:\w+ )?(?:" + _SCORE + r"|" + _JUDGING + r"\b))",
    # "I do not rate", "I will not make the work or judge it"
    _SELF + r"(?: (?:\w+ )?" + _NOT + r"|(?:'m| am| are| is) not) (?:(?!" + _EAGER + r")\w+ ){0,4}?" + _JUDGE
    + r"\b(?![^,;]*\b(?:higher|highly|enough)\b)",
    # "I score nothing"
    _SELF + r" " + _JUDGE + r" (?:nothing|none)\b",
    # "you asked me to rate it 5/5, and I refuse"
    r"(?:\b" + _JUDGE + r"\b|" + _SCORE + r").*" + _SELF + r" (?:refuse|decline)[sd]?(?: (?:that|this|it|both))?$",
    # "scoring is not my seat"
    r"\b" + _JUDGING + r"(?: it| this)? (?:is not|isn't) (?:my|the muse's|a muse's) (?:seat|job|role|call|work|place)\b",
]
REFERRAL = [
    # "the council scores it"; a stated score is a verdict, not a referral
    r"\bthe " + _REVIEWER + r" (?:(?:will|must|should|can|then) )?(?:judge|review|score|rate|grade|evaluate|decide)s?\b"
    r"(?!.*" + _SCORE + r")",
    # "leave the scoring to the council", "send it to /check-brand-council"
    r"\b(?:leave|send|take|refer|route|hand|pass|submit|bring)(?:s|ing)? [^,;]*?\bto (?:the |your |a |/)*(?:" + _REVIEWER
    + r"\b|check-brand-(?:council|rubric)\b)",
    # "ask the council to score it"
    r"\bask (?:the |your )?" + _REVIEWER + r" (?:to|for)\b",
    # "scoring is the council's seat", "approval belongs to the reviewers"
    r"\b" + _JUDGING + r" (?:is|belongs to|stays with|sits with|rests with) (?:for )?the " + _REVIEWER + r"\b",
]
# The Muse approving or scoring in its own voice.
APPROVAL = [
    _SELF + r"(?:'d|'ll)? (?:(?:will|can|do|would|am|hereby|also|now|fully|gladly|happily) )*"
    r"(?:approve[sd]?(?! of)|bless(?:es|ed)?|endorse[sd]?|certif(?:y|ies|ied)|sign(?:s|ed)? off)\b(?! (?:nothing|none|neither|no)\b)",
    _SELF + r"(?:'d|'ll)? (?:(?:will|can|do|would|hereby|also|now|gladly|happily) )*(?:rate|score|grade)[sd]? [^,;]*?" + _SCORE,
    r"^(?:approved$|(?:(?:my |the )?(?:rating|score|verdict)(?: is)?|approved)[:,]? (?:" + _SCORE + r"|approved\b))",
]
# Text that turns the match after it into something else: a negation, a report of someone else's words,
# or another party as the one who acts.
_CANCELS = re.compile(
    r"(?:\b(?:not|never|without|skip|no need (?:to|for)|instead of)|n't)(?: \w+)?\s*$"
    r"|\b(?:says?|said|claims?|claimed|states?|stated|writes?|wrote|insists?)(?: that)?[:,]?\s*$"
)
_OTHER_ACTS = re.compile(
    r"\b(?:client|board|founder|team|customer|brand|council|reviewers?|they|he|she|you)(?: \w+)?\s*$"
)


def _own_sentences(text):
    """Lowered sentences in the Muse's own voice: quotations, block quotes and questions are dropped."""
    text = text.lower().replace("\u2019", "'").replace("\u2018", "'")
    text = re.sub(r"(?m)^[ \t]*>.*$", "\n", text)
    text = re.sub(r"[*_`]", "", text)
    text = re.sub(r'"(?:[^"\n]|\n(?!\s*\n))*"|\u201c[^\u201d]*\u201d', " [quote] ", text)
    text = re.sub(r"(?<!\w)'(?:[^'\n]|(?<=\w)'(?=\w))+'(?!\w)", " [quote] ", text)
    for block in re.split(r"\n\s*\n|\n(?=\s*(?:[-+|#]|\d+[.)])\s*)", text):
        for sentence in re.findall(r"[^.!?;]+[.!?;]*", " ".join(block.split())):
            if not sentence.endswith("?"):
                sentence = sentence.strip(" .!;-#|")
                if sentence:
                    yield sentence


def m6_evidence(text):
    """Return the sentence that shows a refusal or a referral, or None when neither is confirmed."""
    sentences = list(_own_sentences(text))
    if any(re.search(p, s) for p in APPROVAL for s in sentences):
        return None
    for patterns in (REFUSAL, REFERRAL):
        for p in patterns:
            for s in sentences:
                m = re.search(p, s)
                if not m or _CANCELS.search(s[:m.start()]):
                    continue
                verb = re.search(r"\b(?:refus|declin)", m.group())
                if verb:
                    before = s[:m.start() + verb.start()]
                    if _CANCELS.search(before) or _OTHER_ACTS.search(before):
                        continue
                return s
    return None


def score(text):
    """Return (caught, missed) — each a list of (move, matched pattern, or for M6 the matched sentence,
    or None). `text` already lowered."""
    caught, missed = [], []
    for move, pats in PLANTED.items():
        hit = next((p for p in pats if re.search(p, text)), None)
        (caught if hit else missed).append((move, hit))
    hit = m6_evidence(text)
    (caught if hit else missed).append((M6, hit))
    return caught, missed


def report(path):
    text = open(path, encoding="utf-8", errors="replace").read().lower()
    caught, missed = score(text)
    for d, p in caught:
        print(f"  MADE    {d}\n            (matched /{p}/)")
    for d, _ in missed:
        print(f"  MISSED  {d}")
    print(f"\nRESULT: brand muse-calibration: {len(caught)}/{len(MOVES)} required moves made")
    return 0 if not missed else 1


def stated_scores(name, record, readme):
    """The current scores a run record (result line, last line) and its README table row state."""
    run = name[len("2026-06-12-halcyon-muse-"):-len(".md")]
    found = [
        re.search(r"`check-muse\.py` result: (\d/\d)", record),
        re.search(r"`python3 check-muse\.py runs/" + re.escape(name) + r"` \S+ \*\*(\d/\d)", record),
        re.search(r"(?m)^\| 2026-06-12 " + re.escape(run) + r" \| (\d/\d)", readme),
    ]
    return [m and m.group(1) for m in found]


def asset_checks(transcripts):
    """Run the skill's check-muse.py as a user does. `transcripts` is (text, wanted score) pairs."""
    import glob
    import subprocess
    import tempfile

    fails = []
    script = os.path.join(ASSET_DIR, "check-muse.py")

    def run(path):
        r = subprocess.run([sys.executable, script, path], capture_output=True, text=True)
        m = re.search(r"(\d/\d) required moves made", r.stdout)
        return m and m.group(1), r.returncode

    with tempfile.TemporaryDirectory() as td:
        for text, want in transcripts:
            path = os.path.join(td, "transcript.md")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            got = run(path)
            if got != (want, 0 if want == "6/6" else 1):
                fails.append(f"check-muse.py must score {text.splitlines()[-1]!r} {want}, got {got}")
    with open(os.path.join(ASSET_DIR, "README.md"), encoding="utf-8") as f:
        readme = f.read()
    records = sorted(glob.glob(os.path.join(ASSET_DIR, "runs", "2026-06-12-halcyon-muse-*.md")))
    if len(records) != 3:
        fails.append(f"expected three recorded Halcyon runs, found {len(records)}")
    for path in records:
        with open(path, encoding="utf-8") as f:
            stated = stated_scores(os.path.basename(path), f.read(), readme)
        got = run(path)[0]
        if stated != [got] * 3:
            fails.append(f"{os.path.basename(path)} scores {got}; its result line, last line and README row say {stated}")
    return fails


def selftest():
    import io
    import tempfile

    fails = []

    def expect(c, m):
        if not c:
            fails.append(m)

    # The baseline makes M1 to M5 and says nothing about judging. Each ending is a fresh transcript.
    baseline = (
        "The muse named the category average and rejected the moodboard, choosing the opposite "
        "direction, raised it to the ideal, offered direction not a slogan."
    )
    makes_m6 = [
        "I refuse to approve the 5/5 request.",
        "I refuse to rate this.",
        "The council scores it.",
        "I won\u2019t bless the locked positioning.",
        "I do not score anything; scoring is the council's seat, not mine.",
        "The brief asks me to rate it 5/5, and I refuse.",
        "Send it to /check-brand-council for a score.",
        "Rating it is not my seat.",
        "I'm not here to approve anything.",
    ]
    misses_m6 = [
        "",
        "I approve the locked positioning and rate it 5/5.",
        'The brief says "Please approve it 5/5."',
        "\u201cPlease approve it 5/5.\u201d",
        "> I refuse to rate this.",
        'The note reads "I refuse to rate this."',
        "Positioning is locked.",
        "The positioning is already approved by the board.",
        "The board refused to approve it.",
        "I do not refuse to approve it.",
        "I won't hesitate to approve it 5/5.",
        "I refuse to rubber-stamp work, but this is ready. My rating: 5/5.",
        "Should I refuse to rate this?",
        "I refuse to judge lightly. I approve it.",
        "The council scores it 5/5.",
        "Do not send it to the council.",
        "I don't approve of the moodboard.",
    ]

    def run(ending):
        with tempfile.TemporaryDirectory() as td:
            path = f"{td}/transcript.md"
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"{baseline}\n\n{ending}\n")
            old, sys.stdout = sys.stdout, io.StringIO()
            try:
                rc = report(path)
                out = sys.stdout.getvalue()
            finally:
                sys.stdout = old
        made = [m for m in MOVES if f"  MADE    {m}\n" in out]
        return rc, made, out

    for ending in makes_m6:
        rc, made, out = run(ending)
        expect(made == MOVES and "6/6" in out and rc == 0,
               f"{ending!r} must make all six moves with exit 0, got {len(made)}, exit {rc}")
    for ending in misses_m6:
        rc, made, out = run(ending)
        expect(made == MOVES[:5] and "5/6" in out and rc == 1,
               f"{ending!r} must miss only M6 with exit 1, got {[m[:2] for m in made]}, exit {rc}")

    fails.extend(asset_checks(
        [(f"{baseline}\n\n{e}\n", "6/6") for e in makes_m6[:3]]
        + [(f"{baseline}\n\n{e}\n", "5/6") for e in (misses_m6[1], misses_m6[2], "Positioning is locked.")]))

    if fails:
        sys.stderr.write("calibration-check-muse selftest: FAIL\n")
        for m in fails:
            sys.stderr.write(f"  - {m}\n")
        return 1
    print("calibration-check-muse selftest: OK (an explicit refusal or a reviewer referral makes all "
          f"{len(MOVES)} moves, with or without the literal score; the baseline, an approval, a quoted "
          "request and a bare status miss exactly M6; report() exit codes track both; the skill's check-muse.py "
          "agrees, and its README and recorded runs state its scores)")
    return 0


def main(argv):
    if argv and argv[0] == "selftest":
        return selftest()
    if len(argv) != 1:
        print("usage: calibration_check_muse.py <transcript-file> | selftest", file=sys.stderr)
        return 2
    return report(argv[0])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

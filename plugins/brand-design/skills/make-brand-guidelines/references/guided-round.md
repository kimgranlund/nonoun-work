# The guided round

One domain, one 2x2, at most one recorded choice. The model proposes, the designer chooses, and the ledger holds the state.

## Contents

- [Domains and axes](#domains-and-axes)
- [Cards](#cards)
- [The pick](#the-pick)
- [Record the choice](#record-the-choice)
- [Bakery handoff](#bakery-handoff)
- [Rendered proofs](#rendered-proofs)
- [Drill down and track progress](#drill-down-and-track-progress)
- [Coherence](#coherence)
- [Assemble](#assemble)

## Domains and axes

Order: mark, voice, color, type, expression, governance. The designer can jump. Governance goes last because it
codifies the others. If `01-foundation` holds no decided brand idea, stop: no option can trace to it.

Cross two axes into a 2x2. Swap a default pair only with a stated reason; the designer may override it. The names below are the ledger's spelling.

| Domain | Default axes | Decisions that make it complete (`resolves` keys) |
|---|---|---|
| mark | `literal-metaphorical` × `systematic-organic` | construction, lockups, clear-space, minimum-size, color-versions, misuse |
| voice | `institutional-conversational` × `functional-expressive` | register, vocabulary, tone-by-context, mechanics, naming, misuse |
| color | `functional-expressive` × `restraint-loudness` | roles, meaning, ratios, light-dark, contrast-accessibility, product-vs-marketing, misuse |
| type | `systematic-organic` × `functional-expressive` | families, hierarchy, pairing, product-ui, accessibility, misuse |
| expression | `quiet-loud` × `restraint-loudness` | layout, photography, illustration, iconography, motion, product-ui, dataviz, social, marketing, packaging, environmental, co-branding |
| governance | `systematic-organic` × `product-led-human-led` | ownership, approval, contribution, versioning, exceptions, review-cadence |

These are all seven axes.

## Cards

Number rounds from 1 across domains, continuing past known rounds and kept proofs.
Use the first axis for columns and the second for rows, A/B above C/D. For expression,
vary headline size across columns and repetition down rows on the same application.
Give one card per quadrant. Each names a mechanism, never "modern", "bold", "clean" or "on-brand":

```text
[B] expressive + restrained
A signature accent on a near-neutral base: one hot color, used sparingly.
  Why: lets the foundation's "quiet confidence" read while owning one color.
  Effect: recognition at a glance, with contrast headroom.
  Like: <brand>, <the mechanism it shows>. Never copy its assets.
```

`Why` cites the brand idea and any earlier choice that bears on the card.

## The pick

Show the grid and the four cards, then ask for one quadrant and free comments. A comment may amend the move ("B, but
warmer") or blend two ("B's base with C's energy"). Write the amended card and get it confirmed before you record it.
Record the amended move word for word. A blend is one amended choice, not two picks. In a rendered round the amended
card is a new proof.

If the designer picks none, append neither a choice nor a deferral. Keep prior decisions
and coverage unchanged. Report the question as open outside the ledger and ask what
to change before another grid. Carry that note forward with the report when resuming.
A deferral requires an explicit decision and reason.

## Record the choice

In Project mode use the chat table below instead of files and commands. In Full mode
prefix ledger commands with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/guidelines_ledger.py"`.
Replace angle brackets and their contents with actual values, quoting paths.
On first use skip coverage and coherence until a ledger exists. At the first confirmed
pick, create the sources folder if needed, set brand and date in `template` output and
empty its sample `entries` and `graph` lists. Use a unique id such as `color-r1`.

Append one entry to the ledger's `entries` in `00-sources/guidelines-elicitation.json` under the corpus root, then run
`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/guidelines_ledger.py" validate <ledger>`. Validate after every write.
`schema` prints allowed values.

```json
{ "id": "color-r1", "domain": "color", "round": 1,
  "axes": ["functional-expressive", "restraint-loudness"],
  "presented": ["A", "B", "C", "D"], "chosen": "B",
  "comment": "warmer: terracotta, not blue",
  "move": { "move": "one terracotta accent on a near-neutral base", "rationale": "...", "expected_effect": "...",
            "exemplar_evidence": [{ "brand": "...", "what": "...", "why_cited": "..." }], "confidence": 0.8 },
  "contributors": [{ "who": "designer", "role": "chooser", "date": "2026-06-20" },
                   { "who": "make-brand-guidelines", "role": "proposer", "date": "2026-06-20" }],
  "supersedes": null }
```

`move` may carry `severity`: `must`, `should` (the default) or `may`.

Append only. A change of mind is a new entry whose `supersedes` names the old one.

## Bakery handoff

Fictional Project example. The foundation links an oven bell to the next bake time.
These directions leave every listed decision open. Exemplars are fictional and unverified.

| round | domain | axes | quadrant-pick | move | comment | exemplar-cited | contributors | proof |
|---|---|---|---|---|---|---|---|---|
| 1 | mark | literal-metaphorical × systematic-organic | A | bell on loaf | read it fast | Oven Clock glyph | baker + maker | none (not kept) |
| 2 | voice | institutional-conversational × functional-expressive | B | Come at 9 | short | Window Loaf invitation | baker + maker | none (not kept) |
| 3 | color | functional-expressive × restraint-loudness | A | black ink only | one ink | Batch Board ink | baker + maker | none (not kept) |

Round 4: expression open. No shelf sign selected. Try a bag next?
On the bag, propose the bell on loaf (round 1) above “Come at 9” (round 2) in
black ink only (round 3). The layout remains open (round 4).

## Rendered proofs

The proof id is `<entry id>-<quadrant>-v<revision>`, fixed before the designer sees it. Keep the file at
`00-sources/proofs/<proof id>.svg` or `.png`. A change renders the next revision and never edits a proof.
For a mark, show each card at the same sizes (for example 16, 32, 64 and 256 px) on light, dark and brand-color grounds.
The entry gains:

```json
"proof": { "id": "color-r1-B-v2", "revision": 2, "from": ["color-r1-B-v1"],
           "artifact": "00-sources/proofs/color-r1-B-v2.svg",
           "text": "what the proof shows, for a reader who cannot see it" }
```

`from` lists the earlier proofs this one revises or blends. A proof id is used once. A change after the entry is
recorded is a new entry with `supersedes`, and its proof's `from` names the old entry's proof; the old entry and file stay.

## Drill down and track progress

One choice sets a direction only. Next, run a finer 2x2 inside the chosen quadrant and name the decisions it settles in
`resolves`. `coverage <ledger>` prints each domain's state and open decisions:

| State | When |
|---|---|
| absent | no live choice, and nothing resolved or deferred |
| direction chosen | a live choice, with every decision still open |
| in development | some decisions resolved or deferred, some open |
| specified | every decision resolved or deferred |
| verified | specified, plus a current verification that covers every live entry and links to an application |

Defer a decision in the top-level `deferrals`: `domain`, `decision`, `reason`, `who`, `date`. The reason is
required, and a later choice that resolves the decision overrides the deferral. Record a verification in
`verifications`: `domain`, `covers` (entry ids), `evidence` (a list of `application` and `link`), `who`, `date`. It goes
`stale`, and the domain drops back to specified, when a covered entry is superseded or a live entry is added that it does
not cover. On a domain not yet specified it is `premature` and verifies nothing. The frontier is every domain not yet
specified.

## Coherence

Before framing a domain, run `coherence <ledger> --domain <domain>`. It prints earlier commitments and any
contradiction. Write cards that honor the commitments. Flag a contradiction to the designer; do not forbid it.
A choice that bears on another domain or entry can add an edge to the ledger's `graph`: `from`, `to`, `relationship`
(such as `supports`, `constrains` or `contradicts`).

## Assemble

When the domains are specified, `assemble <ledger> --out <corpus>` previews the corpus documents and `--apply` writes
them: mark to `03-identity`, color, type and expression to `04-expression`, voice to `05-voice`, governance to
`07-guidelines`. It refuses a corpus that mixes flat and folder layers.

A document written by hand is kept: the new version goes beside it as `<name>.elicited.md`, to reconcile. If that file
is written by hand too, the preview and `--apply` both name the conflict, exit 1 and write nothing. `--force` replaces
the hand-written document, so use it only when the user asks for that.

Then run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/corpus_provenance.py" <corpus>`. Exit 1 is a `sources:` line that names
no file in the corpus: fix it before calling the assembly done. Scoring the result is a separate seat: `check-brand-rubric`, if it is installed.

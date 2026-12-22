# The guided round

One domain, one 2x2, one recorded choice. The model proposes, the designer chooses, and the ledger holds the state.

## Contents

- [Domains and axes](#domains-and-axes)
- [Cards](#cards)
- [The pick](#the-pick)
- [Record the choice](#record-the-choice)
- [Rendered proofs](#rendered-proofs)
- [Drill down and track progress](#drill-down-and-track-progress)
- [Coherence](#coherence)
- [Assemble](#assemble)

## Domains and axes

Order: mark, voice, color, type, expression, governance. The designer can jump. Governance goes last because it
codifies the others. If `01-foundation` holds no decided brand idea, stop: no option can trace to it.

Cross two axes into a 2x2. Swap a default pair only with a stated reason. The names below are the ledger's spelling.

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

One card per quadrant, A to D. Each names a mechanism, never "modern", "bold" or "on-brand":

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
A blend is one amended choice, not two picks.

## Record the choice

Append one entry to `00-sources/guidelines-elicitation.json` under the corpus root, then run
`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/guidelines_ledger.py" validate <ledger>`. `template` prints an empty ledger and
`schema` prints every allowed value.

```json
{ "id": "color-r1", "domain": "color", "round": 1,
  "axes": ["functional-expressive", "restraint-loudness"],
  "presented": ["A", "B", "C", "D"], "chosen": "B",
  "comment": "warmer: terracotta, not blue",
  "move": { "move": "one terracotta accent on a near-neutral base", "rationale": "...", "expected_effect": "...",
            "exemplar_evidence": [{ "brand": "...", "what": "...", "why_cited": "..." }], "confidence": 0.8 },
  "contributors": [{ "who": "designer", "role": "chooser", "date": "2026-06-20" }],
  "supersedes": null }
```

Append only. A change of mind is a new entry whose `supersedes` names the old one.

## Rendered proofs

The proof id is `<entry id>-<quadrant>-v<revision>`, fixed before the designer sees it. Keep the file at
`00-sources/proofs/<proof id>.svg` or `.png`. A change renders the next revision and never edits a proof. The entry gains:

```json
"proof": { "id": "color-r1-B-v2", "revision": 2, "from": ["color-r1-B-v1"],
           "artifact": "00-sources/proofs/color-r1-B-v2.svg",
           "text": "what the proof shows, for a reader who cannot see it" }
```

## Drill down and track progress

One choice sets a direction only. Next, run a finer 2x2 inside the chosen quadrant and name the decisions it settles in
`resolves`. `coverage <ledger>` prints each domain's state and open decisions:

| State | When |
|---|---|
| absent | no live choice |
| direction chosen | a choice, with every decision still open |
| in development | some decisions resolved or deferred |
| specified | every decision resolved or deferred |
| verified | specified, plus a verification that covers every live entry and links to an application |

Defer a decision in the top-level `deferrals`: `domain`, `decision`, `reason`, `who`, `date`. Record a verification in
`verifications`: `domain`, `covers` (entry ids), `evidence` (a list of `application` and `link`), `who`, `date`. The
frontier is every domain not yet specified.

## Coherence

Before framing a domain, run `coherence <ledger> --domain <domain>`. It prints earlier commitments and any
contradiction. Write cards that honor the commitments. Flag a contradiction to the designer; do not forbid it.

## Assemble

When the domains are specified, `assemble <ledger> --out <corpus>` previews the corpus documents and `--apply` writes
them: mark to `03-identity`, color, type and expression to `04-expression`, voice to `05-voice`, governance to
`07-guidelines`. It never overwrites a document written by hand; it writes an `.elicited.md` file beside it to
reconcile. Scoring the result is a separate seat: `check-brand-rubric`, if it is installed.

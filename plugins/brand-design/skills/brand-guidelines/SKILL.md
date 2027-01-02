---
name: brand-guidelines
description: >
  The methodology and ledger reference for building brand guidelines by GUIDED CHOICE — the six
  brand domains, the 2×2 quadrant mechanic, the append-only choice ledger, and how choices assemble
  into corpus docs. Use when the user asks about the mechanism itself — "what domains does the
  guidelines loop cover", "how does the choice ledger work", "how do choices assemble into the
  corpus". NOT for actually running the guided loop now — that's make-brand-guidelines, which owns
  the "build brand guidelines" / "give me a 2x2" triggers and cites this pack for posture. NOT for
  strategy (brand-methodology-rules) or copy (brand-writer).
disable-model-invocation: true
user-invocable: true
---

# Brand Guidelines — the guided 2×2 elicitation loop

**Codex host:** Set `${CLAUDE_PLUGIN_ROOT}` to the absolute plugin root (two levels above the skill folder). Claude Code expands it. Run Python 3 commands from the project root. Without the plugin scripts, keep a written ledger and report validation and assembly as unverified.

This reference explains how `make-brand-guidelines` builds guidelines. The designer chooses and corrects concrete options. The ledger keeps those decisions for assembly.

For existing work, cite each fault once with its page detail and test from the relevant guide’s `references/canonical-tests.md`. Without that guide, describe the symptom and leave attribution open.
- `brand-voice-facts` for a promise in a headline, `brand-identity-facts` for a mark in use.
- `brand-advertising-facts` for the offer in an ad, `brand-strategy-facts` for the position.

A finding alone never authorizes a pick. If the foundation is undecided, ask for the brand idea before framing cards.

## Consult table

| Ask | Load |
|---|---|
| The full loop mechanism: the 2×2 recipe, the design-move card, drill-down, the coherence graph, assembly, the brand-decomposer seam; mark variants with the knockout alpha check, and palette proofing on identical artwork | `references/the-loop.md` |
| How to choose a real brand to illustrate a quadrant | `references/exemplars.md` |

This file is the table of contents; the full mechanism is in [`references/the-loop.md`](references/the-loop.md).

## The loop (per domain)

Walks **six domains** — `mark · voice · color · type · expression · governance` — with the
**brand idea** (`01-foundation`) above them as what every option must trace to. Per domain:
**Frame** (read the foundation + ledger coherence, pick the domain's two axes → a 2×2) →
**Generate** (four grounded, exemplar-cited design-move cards A/B/C/D, never generic) →
**Present** (the grid + cards; ask for a pick + comments) → **Capture** (append the typed,
amended choice to the ledger) → **Drill or advance** (a finer 2×2 within the quadrant, or move
on — earlier choices constrain later domains). The ledger is the state; the loop resumes at the
frontier. It MAKES; it never grades its own output.

## The seven axes (cross two → a 2×2)

`functional↔expressive · product-led↔human-led · quiet↔loud · literal↔metaphorical ·
premium-restraint↔campaign-loudness · institutional↔conversational · systematic↔organic` — a
default pair per domain (swappable with a stated reason). → Full mechanism, per-domain default
pairs, the design-move card shape, and drill-down: [`references/the-loop.md`](references/the-loop.md).

## The choice-ledger (mechanized state)

Start with the [empty ledger and first choice](references/the-loop.md#capture--the-choice-ledger). Append confirmed choices to `entries`. For revisions use `supersedes` and retain the original. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/guidelines_ledger.py" validate` after each write. Use `schema` in place of `validate` for field values.

## Assembly + scoring (the loop closes)

Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/guidelines_ledger.py" coverage`. A pick sets direction only. Resolve or explicitly defer every decision to specify a domain. Verification also needs linked application evidence. Preview with `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/guidelines_ledger.py" assemble` even for partial work. Check coverage before adding `--apply`. See [assembly](references/the-loop.md#assembly--scoring-the-loop-closes) for destinations, conflicts and provenance.

Optional handoff to an installed `design-skills:brand-decomposer`: run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/guidelines_ledger.py" card --idea "Bread ready at shift change" -o card.brand.json` with your own foundation idea, then `brand-spec-check.py lint card.brand.json` in that system.

## Relationship to brand-decomposer (parallel, not a dependency)

The optional grader checks the projected spec. It lives in the `nonoun-skills` marketplace. The six domains and seven axes share its vocabulary.

## Provenance

The plugin root README carries the one citation that covers this pack too (source repo, frozen
SHA, date) — "Provenance and disposition" § Phase 3 Track D. Read it there; this pack doesn't
keep its own copy.

## Boundaries

- **Makes, does not grade**. Use `brand-rubrics` or an installed `brand-decomposer` for scoring.
- **Guidelines, not strategy** — the position/POV is `brand-methodology-rules` (this loop *descends from* `01-foundation`, it doesn't decide it).
- **Structure, not copy** — voice *behavior* here; the actual words are the `brand-writer` agent.
- → Full mechanism, the design-move card, drill-down, coherence graph, assembly, the seam: [`references/the-loop.md`](references/the-loop.md).

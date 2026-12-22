---
name: make-brand-guidelines
description: >-
  Use to build brand guidelines by guided 2x2 choice; NOT open strategy work (make-brand). Four
  options per domain (mark, voice, color, type, expression, governance), the designer picks, choices
  accrue into a traced corpus: "give me a 2x2 for the voice". NOT scoring (check-brand-rubric).
disable-model-invocation: false
user-invocable: true
argument-hint: "[domain — mark|voice|color|type|expression|governance; default: resume the frontier]"
---

# make-brand-guidelines

**Codex host:** `${CLAUDE_PLUGIN_ROOT}` below is this plugin's root (two folders above this file) and the `$`-prefixed `ARGUMENTS` placeholder is the user's request text. Claude Code expands both itself.

Guided-choice mode: builds a brand-guidelines section by presenting a 2x2 of concrete options per
domain and letting the designer pick + comment. Posture is maker — options are proposed, the
designer supplies the taste, this never grades its own output (that's `check-brand-rubric`).

Domain to work, or resume the frontier if blank: `$ARGUMENTS` (one of `mark | voice | color | type
| expression | governance`).

## Procedure

1. **Resolve the domain.** Blank `$ARGUMENTS` → resume at the frontier (domains not yet specified)
   and its open decisions from `guidelines_ledger.py coverage`; a named domain → work that one,
   starting from its open decisions. Where coverage prints a `proof:` line, name that exact proof
   id and open its kept artifact before framing the next round.
2. **Ground in the corpus first.** Before generating any option, read `01-foundation` and the
   existing choice-ledger, `00-sources/guidelines-elicitation.json`, under the corpus root (default
   `./brand-corpus`). Every option must trace to the brand idea there.
3. **Run one round** from [the guided round](references/guided-round.md): pick the domain's two axes,
   write four cards, ask for one pick and a comment, confirm any amendment, append the choice,
   validate. For more depth (cited exemplars per domain, mark variants and the transparency check,
   palette proofing), the user can load `brand-guidelines` if it is installed (it is user-only, so the
   Skill tool cannot). Without it the round is complete, but its exemplars come from your own
   knowledge: mark each one unverified unless you checked it, and say so.
4. **Report the round.** Relay the domain worked, the pick captured (with its proof id and
   revision in rendered mode), and the coverage state (the domain's state and its open decisions; a
   domain with one choice is at direction chosen, not done); don't re-explain the mechanism.

## Run modes

**Rendered comparison** (mark, color, type, expression; offer it when the host can render images
and write files): each A to D card is paired with an inspectable proof and a stable proof id
(`<entry id>-<quadrant>-v<revision>`, kept under `00-sources/proofs/`). The four proofs hold
everything constant except the move: a mark at the same sizes, scale and backgrounds, type on
identical copy, color on identical artwork, expression on comparable applications, each with a
readable text equivalent. A revision or blend renders a new proof at the next revision for
confirmation before the append, and the entry's `proof.from` keeps the earlier proof ids as its
revision history. The cards, foundation trace, rationale and citations are unchanged. The
record's fields: [the guided round](references/guided-round.md#rendered-proofs). **Text fallback:** when rendering or
keeping files is unavailable, say so before the round and run the text cards with no `proof`; a
rendering that was not kept is disclosed as unsaved, never recorded as a proof.

**Full** (Claude Code / Cowork) — the mechanized loop: `guidelines_ledger.py` persists the ledger
to disk, validated by construction, with `coherence`/`coverage`/`assemble` all filesystem-backed.
**Project single-context** (no bundled `guidelines_ledger.py` reachable — an actual environment
class, never inferred from a transient script error in Full mode, which is a failure branch, not
a mode switch) — this skill **degrades to an in-chat ledger**: render the accumulated choices as a
Markdown table (columns: `domain, axes, quadrant-pick, comment, exemplar-cited, contributors, proof`,
the last naming the proof id shown, or `none (not kept)`, since nothing persists here)
in the response each round, disclosed as a degraded substitute for the mechanized ledger (not
equivalent — no `coherence`/`assemble` gating). The user re-uploads or re-pastes that table at the
start of a later session to resume the frontier; no table pasted → treat as an empty ledger and
start at domain 1, never assume prior coverage. Nothing is silently lost, but nothing is silently
persisted either.

## Failure branches

- A card can only be written by asserting rather than tracing it to `01-foundation` → that's an
  undone foundation, not an elicitation problem: say so, and point at `make-brand` to ground it
  first, rather than forcing an ungrounded card.
- `$ARGUMENTS` names a domain outside the six → say so and list the six; don't guess the nearest
  one.

## Done / NOT done

**Full mode:** done when a choice is appended and validated, with its `proof` when the round was
rendered, and the coverage state is relayed. **Project mode:** done when the
round's pick is captured in the in-chat ledger table (disclosed as degraded, per Run modes) and
the updated table is relayed in full. Either mode, NOT done if a design-move card was generated
without tracing it to `01-foundation`, an amended or blended pick was appended before the designer
confirmed it, or the ledger was edited in place instead of superseded.

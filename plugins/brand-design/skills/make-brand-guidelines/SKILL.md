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

Propose four options per domain. The designer chooses. Leave grading to `check-brand-rubric`.
`$ARGUMENTS` names a domain or is blank to resume.

## Procedure

1. **Ground each card** in the decided idea in `01-foundation` under the corpus root
   (default `./brand-corpus`). In chat, ask for that text if missing. Read the ledger per Run modes.
2. **Resolve the domain.** Use the requested domain or the first still unspecified in
   [the guided round](references/guided-round.md). Start with its open decisions. In Full mode
   run coverage first on an existing ledger. Name each relevant `proof:` id and open its kept artifact.
3. **Run one round** following that guide. Check prior commitments, cross two axes, show four cards,
   ask for one pick and comment. Confirm amendments before recording. With no pick leave the
   question open. For more depth (cited exemplars per domain, mark variants and the transparency check,
   palette proofing), the user can load `brand-guidelines` if it is installed (it is user-only, so the
   Skill tool cannot). Without it, draw exemplars from your own
   knowledge: mark each one unverified unless you checked it, and say so.
4. **Report** each confirmed move with round, domain, pick and any proof id and revision.
   Give domain state and open decisions. One direction alone leaves all its decisions open.
   List unanswered rounds separately, including the round, domain and what remains open.

## Run modes

**Rendered comparison** (mark, color, type, expression; offer in Full mode when the host can render images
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

**Full** (bundled `guidelines_ledger.py` available): use the guide's commands and
`00-sources/guidelines-elicitation.json` under the corpus root. Stop on errors. Never switch modes.

**Project** (no script available): disclose that nothing persists and there is no automated
coherence, coverage or assembly. Use text cards. Check commitments and progress manually
against the guide. Return the full in-chat ledger each round as a Markdown table:
`round, domain, axes, quadrant-pick, move, comment, exemplar-cited, contributors, proof`.
Use `none (not kept)` for proof. Include any resolutions or superseded round with the move.
Resume from the pasted table and open notes. Without a table assume no choices and start
at mark unless another domain was requested.

## Failure branches

- A card can only be written by asserting rather than tracing it to `01-foundation` → that's an
  undone foundation, not an elicitation problem: say so, and point at `make-brand` to ground it
  first, rather than forcing an ungrounded card.
- `$ARGUMENTS` names a domain outside the six → say so and list the six; don't guess the nearest
  one.

## Done / NOT done

A confirmed choice requires an append and validation in Full mode or the updated table
in Project mode, plus the report. Keep any rendered proof. Supersede earlier choices,
never edit them. An unanswered round stays open even after reporting.

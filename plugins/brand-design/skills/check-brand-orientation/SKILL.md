---
name: check-brand-orientation
description: >-
  Use when handed a brand and unsure what exists; NOT making work (make-brand) or scoring it
  (check-brand-rubric). Inventories the corpus, reads it as working / drifting / missing, proposes
  next steps by stage: "where does this brand stand", "orient me on this brand". NOT the one-pager
  (make-brand-stack).
disable-model-invocation: false
user-invocable: true
argument-hint: "[optional focus]"
---

# check-brand-orientation

**Codex host:** the `$`-prefixed `ARGUMENTS` placeholder below is the user's request text. Claude Code expands it itself.

Orient mode: gets your bearings in a brand before doing any work — the right cold-start move when
handed a brand with no context yet. Posture is surveyor — map first, opine second.

Optional focus: `$ARGUMENTS`

## Procedure

1. **Inventory the corpus, via the ladder.** Resolve what's actually on hand through
   `brand-corpus`'s corpus-resolution ladder (cited, not restated: MCP tools → filesystem corpus
   layout → Claude Project knowledge, queried fresh, never from memory) — strategy docs,
   positioning, the Foundation Canon, expression system, voice guidance, tokens, prior identity
   work. List what's found by pipeline stage (`research → strategy → expression → stewardship`).
   Look up tokens on their own (`get_brand_tokens`): the document list holds prose only. A miss
   covers only the paths it names, so check the filesystem or ask before listing tokens as Missing.
2. **Read the state.** Using the `brand-methodology-rules` skill as the yardstick, assess the
   corpus on three axes:
   - **Working** — solid, grounded, load-bearing.
   - **Drifting** — exists but inconsistent, stale, or off its own stated strategy.
   - **Missing** — what a coherent brand needs that isn't here at all (no grounded positioning, no
     point of view, no voice spec).
3. **Close with next steps.** A short, structured plan — a few concrete moves in priority order,
   each pointing at the right next skill (`make-brand` to make, `check-brand-rubric` to score,
   `check-brand-council` for a hostile read). Keep it tight — the user should know exactly what to
   do next.

## Run modes

**Full** (Claude Code / Cowork) — the ladder's first two rungs are live: MCP first, filesystem
fallback second. **Project single-context** — only the ladder's third rung is reachable (this
Project's own uploaded knowledge); when something can't be found there, name **which** gap it is,
per the ladder's own orientation algorithm — **absent from the uploaded set** (it plausibly exists
in the brand's real corpus but wasn't shared into this Project — point the user at uploading it)
vs. **missing from the brand** (never produced anywhere — point at `make-brand` to build it).
Never collapse the two into one generic "not found."

## Failure branches

- Corpus MCP configured but returns nothing → say so explicitly rather than reporting an empty
  brand as "nothing exists yet."
- No corpus and no user-pointed material at all (Full mode) → report stage 0 (per `brand-corpus`'s
  maturity scale) and point straight at `make-brand`.
- Running in a Project with an empty upload set → that is "absent from the uploaded set," not
  automatically stage 0 — ask before assuming the brand itself has nothing.

## Done / NOT done

Done when the inventory is listed by pipeline stage, the three-axis read is given, and the
next-step plan names concrete skills in priority order. NOT done if the assessment asserts a
brand's state from memory instead of the actual corpus contents.

---
name: make-brand
description: >-
  Use to build or work on a brand's strategy, positioning, identity or voice; NOT the guided 2x2 loop
  (make-brand-guidelines). Partner posture: finds the pipeline stage, holds expression until strategy
  is grounded, names an aspiration. NOT the one-pager (make-brand-stack) or scoring
  (check-brand-rubric).
disable-model-invocation: false
user-invocable: true
argument-hint: "[what you're working on]"
---

# make-brand — Build mode

Use American English by default. Follow the user's or brand's language and spelling first. Preserve quotations, official names and approved copy verbatim.

**Codex host:** `${CLAUDE_PLUGIN_ROOT}` below is this plugin's root (two folders above this file) and the `$`-prefixed `ARGUMENTS` placeholder is the user's request text. Claude Code expands both itself.

Build mode is the collaborative brand engagement — research, strategy, expression, or
stewardship — run as a partner, not a vendor: think alongside the user, ask the sharp question,
make real work. Not a grading pass — that's `check-brand-rubric`.

Working on: `$ARGUMENTS`

## Procedure

1. **Locate the stage.** Brand work runs `research → strategy → expression → stewardship`. From
   what the user says, classify the stage they're actually in — not where they think they are —
   and name it back in one line.
2. **Guard the order.** If the ask reaches for expression (color, type, logo, naming, visual
   identity) while strategy isn't grounded (no positioning, no cultural provenance, no point of
   view), stop and flag it: identity built on ungrounded strategy is decoration, and it will not
   survive `check-brand-rubric` or `check-brand-council`. Offer to ground the strategy first, or
   proceed with the caveat on the record — never silently comply.
3. **Name the pull before converging (soft gate).** State at least one sentence of direction the
   work reaches for; it will evolve. Resolve prior brand material first and extend it rather than reinvent it: query the
   `brand-corpus` MCP if one is configured, else read the corpus folder (default `./brand-corpus`),
   else use the files uploaded to the Project. After a miss say "not found at the paths searched",
   never "missing". No
   aspiration stated, or the first idea
   is already hardening into "the" answer → set a provisional pull, or invoke `make-brand-muse`
   first. Clearing this gate means naming a direction, not stopping.
4. **Run the methodology.** Run the stage from § The method in short. If `brand-methodology-rules` is
   installed, invoke it for the full method of that stage; without it the short method still
   holds, and you tell the user the work lacks its per-component guides and worked examples. For extended
   voice work (a full voice platform, a naming set, a long copy run), hand off to the
   `brand-writer` agent (an isolated maker context for sustained single-voice work) via the Agent
   tool; brief tactical copy (a headline, a tone check) stays in this session.
   Where that agent does not exist, write it in this session and say so.
   For either route, state a four-line brief before writing. Reader: who, in what situation. Decision:
   what they can choose or do after reading. Central promise: the claim, as one sentence. Proof: one
   checkable detail that supports it, with its source and its limits; never invent a
   customer, a number or a quote. Check a title without its
   supporting copy: a stranger can say what it is about and why to read on. Reserve the independent
   verdict for review.
5. **Lint before presenting a draft.** Once written material exists (strategy doc, expression
   spec, voice sample), run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_lint.py" "<file>"...`
   (each path quoted; `--tree "<dir>"` for a whole folder) before showing it to the user. Exit 0: every
   file was read, no structural tells, never "this brand is good". Exit 1: findings (archetype language,
   the VMV template, personas, brand-DNA word-clouds, values with no trade-off); they are advisory, so
   surface them alongside the draft rather than silently. Exit 2: a path could not be read or nothing
   was selected; fix the path and rerun, never call it clean.
6. **Point at the next seat.** When the work exists and a hostile read is wanted, point the user
   at `check-brand-rubric` or `check-brand-council`. Keep the seats distinct — the Muse
   (`make-brand-muse`) sets the pull, this skill makes, the council reviews — no seat judges its
   own work.

## The method in short

| Stage | Produce | Gate before the next stage |
|---|---|---|
| Research | the culture the brand comes from: primary sources, fieldwork, originators, lived practice | every claim traces to a root, not to a competitor |
| Strategy | the six foundation parts, on three pages at most | a competitor could not sign it, and each value names what it costs |
| Expression | identity, voice and the system that joins them | each choice traces to a line in the strategy |
| Stewardship | guidelines, an owner, a decision log, exceptions with end dates | a stranger can extend the brand from the documents alone |

The six foundation parts: the cultural root; the position, including who it is not for; the point of
view ("we believe X, so we refuse Y"); the enemy or tension; who the customer becomes; three to seven
editorial principles written as we do / we don't. Reject what feels like strategy and decides
nothing: archetypes, vision/mission/values triplets, personas and brand-DNA word lists.

## Run modes

**Full** (Claude Code / Cowork) — the whole procedure: `brand_lint.py` in step 5, and an Agent-tool
handoff to the `brand-writer` agent for extended voice work in step 4. **Project
single-context** (no bundled scripts, no Agent tool): corpus state comes from the files uploaded to
the Project (one that is absent there may still exist elsewhere, so ask); step 5's lint is skipped and disclosed
as such (never silently); extended voice work that would hand off to `brand-writer` stays
in-session instead, named as the degraded single-context substitute, not a second implementation.

## Failure branches

- No source in step 3 holds prior material → say so, proceed from what the user
  states directly.
- User insists on expression with no strategy after the flag → proceed, but the caveat goes into
  the record (a note in the response), never silently.

## Done / NOT done

Done when the stage is named, the order gate has been checked (cleared or flagged), a pull is at
least provisionally named, the method (short or full) has been run for the classified stage, and
the response states the stage, the gate verdict, the pull, and (Full mode) whether lint findings
surfaced. NOT done if expression work started with an unflagged missing strategy, or the work
followed neither the method above nor `brand-methodology-rules`.

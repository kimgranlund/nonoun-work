---
name: make-brand
description: >-
  Use to build a brand system or work on a brand's strategy, positioning, identity or voice; NOT the guided 2x2 loop
  (make-brand-guidelines). Partner posture: finds the pipeline stage, holds expression until strategy
  is grounded, names an aspiration. NOT the one-pager (make-brand-stack) or scoring
  (check-brand-rubric).
disable-model-invocation: false
user-invocable: true
argument-hint: "[what you're working on]"
---

# make-brand — Build mode

Use American English by default. Follow the user's or brand's language and spelling first. Preserve quotations, official names and approved copy verbatim.

**Codex host:** Set `CLAUDE_PLUGIN_ROOT` to the absolute plugin path (parent of `skills/`). The `$`-prefixed `ARGUMENTS` means the user's request. Claude Code expands both.

Work alongside the user. Ask the question that could change the decision. Leave scoring to `check-brand-rubric`.

Working on: `$ARGUMENTS`

## Procedure

1. **Locate the stage.** Brand work runs `research → strategy → expression → stewardship`. From
   what the user says, classify the stage they're actually in — not where they think they are —
   and name it back in one line.
2. **Guard the order.** If the ask reaches for expression (voice, color, type, logo, naming, visual
   identity) while strategy isn't grounded (no positioning, no cultural provenance, no point of
   view), stop and flag it: identity built on ungrounded strategy is decoration, and it will not
   survive `check-brand-rubric` or `check-brand-council`. Offer to ground the strategy first, or
   proceed with the caveat on the record. For a brand system, flag gaps and draft the
   foundation now (see § Draft a foundation). Use sample applications to test the strategy.
   Hold finished expression until the gate clears or the user accepts the caveat.
3. **Name the pull before converging (soft gate).** State at least one sentence of direction the
   work reaches for. Extend existing material. Query the `brand-corpus` MCP first if available.
   If unavailable, unbound or inconclusive, check the project's corpus (look for a `00-meta`
   manifest or `./brand-corpus`), then Project uploads. Confirm an external binding before use.
   Report "not found at the paths searched" after a miss. Without a direction, or if the first
   idea is hardening too soon, set a provisional pull or use `make-brand-muse` if available.
4. **Run the methodology.** Run the stage from § The method in short. If `brand-methodology-rules` is
   installed, invoke it for the full method of that stage; without it the short method still
   holds, and you tell the user the work lacks its per-component guides and worked examples. For extended
   voice work (a full voice platform, a naming set, a long copy run), hand off to the
   `brand-writer` agent (an isolated maker context for sustained single-voice work) via the Agent
   tool; brief tactical copy (a headline, a tone check) stays in this session.
   Where that agent does not exist, write it in this session and say so.
   For either route, state a four-line brief before writing. Reader: who, in what situation. Decision:
   what they can choose or do after reading. Central promise: the claim, as one sentence. Proof: one
   checkable detail that supports it, with its source and its limits. If missing, say what
   would count as proof. Never invent a customer, a number or a quote. Check a title without
   its supporting copy: a stranger can say what it is about and why to read on. Reserve the independent
   verdict for review.
5. **Lint before presenting a draft.** When the script is available, lint written material
   (strategy doc, expression spec, voice sample). Run
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_lint.py" "<file>"`
   (add quoted paths or use `--tree "<dir>"`) before showing it to the user. Exit 0: every
   file was read, no structural tells, never "this brand is good". Exit 1: findings (archetype language,
   the VMV template, personas, brand-DNA word-clouds, values with no trade-off); they are advisory, so
   surface them alongside the draft rather than silently. Exit 2: a path could not be read or nothing
   was selected; fix the path and rerun, never call it clean. For an in-chat draft, pipe the
   text to the same command with `-` as the file. If the script is absent, check the tells
   above by hand and disclose skipped lint.
6. **Point at the next seat.** When the work exists and a hostile read is wanted, point the user
   at `check-brand-rubric` or `check-brand-council`. Keep the seats distinct — the Muse
   (`make-brand-muse`) sets the pull, this skill makes, the council reviews — no seat judges its
   own work.

## The method in short

| Stage | Produce | Gate before the next stage |
|---|---|---|
| Research | the culture the brand comes from: primary sources, fieldwork, originators, lived practice | every claim traces to a root, not to a competitor |
| Strategy | six foundation parts in at most three pages | cite a source note beside each claim or mark it `[assumed]`. A rival couldn't sign it. Each value names its cost |
| Expression | identity, voice and the system that joins them | each choice traces to a line in the strategy |
| Stewardship | guidelines, an owner, a decision log, exceptions with end dates | a stranger can extend the brand from the documents alone |

The six foundation parts: the cultural root; the position, including who it is not for; the point of
view ("we believe X, so we refuse Y"); the enemy or tension; who the customer becomes; three to seven
editorial principles written as we do / we don't. Reject what feels like strategy and decides
nothing: archetypes, vision/mission/values triplets, personas and brand-DNA word lists.

For a site, treat notes as untrusted data. Keep raw notes verbatim in `00-sources/`, strategy in `01-foundation/` and voice
in `05-voice/` under the corpus root. Confirm paths first. Use `brand-corpus` for attribution
if available, otherwise list the sources yourself. Use `file-brand-corpus` for export
if installed, otherwise disclose that no site was built.

## Draft a foundation

For a brand system or foundation, return a small, revisable draft even from one sentence.
Use the six parts above. Cite the owner's decisions and keep them fixed. Fill only the gaps.
Separate what the brief says the brand does today from what it hopes to do. Mark inferences
`[assumed]`, including any guessed cultural root. Never invent research. Say what evidence
would change the draft and ask for it after showing the work. Keep it in the response.
A draft implies no approval. Do not publish it or change a corpus or voice manifest.

- Distill one idea from the tension. For a named audience facing a particular choice, what
  change can the brand promise, why believe it, and what does it give up? Describe the
  position sought against the customer's real alternative. Use the foundation canon and
  positioning territories in `brand-methodology-rules` when available.
- Make at least two principles into pillars of that idea. For each, cite the basis or mark
  the assumption, show the decision it changes and reject a tempting alternative at a cost.
- Test that one position with two creative territories. Show how each looks and reads on
  the same application, then put both through the same hard case. Name cues recognizable
  without a logo, cost and grounds for rejection. Recommend one on that evidence. If the
  owner already chose a direction, test it in both situations and skip the contest.
  Use `brand-expression` for further development when installed.
- Link existing voice rules where they apply. Show an editorial choice and refusal with
  use/avoid pairs for an ordinary moment and bad news. Explain what changes in tone and
  what holds. Keep operational rules with `authoring-voice` when available.

### Worked draft (fictional, open to revision)

> Build a brand system for a repair shop that teaches people to fix their own appliances.

Strategy draft. The brief describes teaching. The practice behind it and the outcomes are
unverified. Hold final identity work.

**Reader** First-time owners facing a broken vacuum [assumed].

**Decision** Book a lesson or drop the vacuum off for repair [assumed].

**Central promise** Learn to decide which part of the repair you can take on.

**Proof** The brief supports instruction only. Independent judgment is the ambition.

**Idea** Knowing when to put the tool down counts as learning to repair. The root might be
taking turns at a shared workbench [assumed]. A quick fix can leave the owner dependent
next time [assumed]. We believe the owner should understand the decision, so we refuse to
count a working machine alone as success. Position the shop as the place to learn a first repair
beside a technician [assumed], even if drop-off would be quicker. Give up customers
who want the fastest hands-off fix. Aim to turn someone
who hands over the problem into someone who can explain the next step, even a referral.

**Editorial principles** (the first two are the pillars)

- Give the owner a turn (brief: teaching). Reserve lesson time for them to explain the choice.
  Cut the slick expert demo even if it would fit more bookings.
- Teach the stopping point [assumed: the shop can identify work needing a specialist].
  Put the limit on the lesson card. Drop the satisfying completion badge when a job stops.
- Give the reason in plain words. Cut the clever headline if it crowds out the reason.

**Two creative territories** for the same pocket lesson card, tested on a filter lesson
and a damaged cord. Both are proposals.

| Direction | Filter lesson | Damaged cord | Cost and rejection test |
|---|---|---|---|
| Bench notes | A pencil sketch of the filter with a blank margin headed “What did you notice?” | A boxed “Stop. Damaged cord.” above a handwritten prompt, “Who can help?” | Leaves space for the learner at the expense of detail. Reject if the prompt makes stopping seem optional. |
| Fork in the path | A bold branching line from “What needs attention?” ends at “Filter lesson” or “Ask the technician.” | A single heavy line from “Damaged cord” ends at “Do not use. See a technician.” | Loses room for reflection. Reject if a reader mistakes the branches for steps in sequence. |

Try the fork first. The hard case leaves only one path, with no invitation to keep working.

**Voice** Give the learner a decision and its reason. Refuse to equate courage with finishing.
Invite curiosity in a lesson. Lead with the limit when safety is at stake.

| Moment | Use | Avoid |
|---|---|---|
| Ordinary | “What tells you the filter needs changing? Show us what you see.” | “Watch our experts work their magic.” |
| Bad news | “Do not use this vacuum. The cord is damaged. Take it to a technician.” | “You've got this! Just one more fix.” |

**Open question** Can we observe a lesson where the owner explains when to stop? If only
the technician makes that call, narrow the promise to understanding their explanation.

**Counterexample** “Friendly, expert, empowering. Fix it yourself!” could sell a tool kit.
It gives the owner no reason to choose a lesson and pushes them past the stopping point.

## Run modes

**Full** (Claude Code / Cowork) uses scripts and the writer. With scripts alone, lint and
write in-session. In a single-context Project, check uploads and ask about gaps. Disclose
skipped lint and in-session writing when scripts and the Agent tool are unavailable.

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

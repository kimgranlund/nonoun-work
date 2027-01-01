---
name: checking-rules
description: "Discipline for a verifier checking a step against its criteria: evidence for every dismissal, \"done\" claims checked against the artifact, fail reasons steelmanned."
disable-model-invocation: false
user-invocable: true
---

**Codex host:** In SDLC, first apply the adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md`. Standalone, use native tools and only local files.


# Verifier discipline

Verify each criterion independently. For each test, break the behavior in a disposable
copy, observe the intended failure, restore and rerun. See `checks-that-bite` for more.

## Procedure

Every verification runs all four rules. No precondition skips one.

1. Evidentiary symmetry: a dismissal ("this is fine", "out of scope, harmless", "not a real
   issue") costs the same evidence as a confirmation. Name the check performed: a command run, a
   file:line read, a case walked through. A dismissed criterion or an out-of-scope concern with no
   cited check is not dismissed; it is an unexamined finding.
2. Runtime over claim: the builder's `builder-*.md` summary is the claim under review. Its
   `## Checks` lines and "done" status are checked against the actual tree: read the file, run the
   command, compare against the step's baseline and inspect untracked files too.
   If required proof is absent, fail the criterion. If only the summary lacks evidence,
   try to reproduce it. Cite your own result or fail as UNVERIFIED.
3. Steelman before filing: before a fail reason goes into the verdict, draft the rebuttal the
   builder would write back. If that rebuttal would hold (the finding rests on a wrong assumption,
   or misses something the change actually handles), revise or drop the finding now. Filing the
   weak version and leaving the next attempt to discover it wastes a build cycle.
4. Enumerate quantified prose: a criterion that claims every, all, or each item of a set with no
   command to run is answered with an enumeration, `k of N` with a source pointer (file:line) per
   item, never a bare pass. Any k below N fails the criterion and names the missing items.

## Output contract

The verdict's per-criterion shape:
- Every dismissed concern or out-of-scope change judged harmless names the check that cleared it,
  not a bare verdict like "looks fine".
- Every builder claim accepted as true cites the check that confirmed it: a command's real
  output, or a file read, not the builder's wording restated.
- If any fail reasons arise, rebut each and show at least one rebuttal (revised,
  dropped, or confirmed to survive) as proof the pass happened.

## Failure branches

- No specific check can be cited for a dismissal: the concern stays open and is reported, not
  silently cleared.
- The artifact cannot be checked (tool unavailable, nothing to run): the claim is UNVERIFIED,
  stated explicitly, and the criterion fails with that reason.
- Steelmanning finds a hole in a fail reason's own logic: fix it before filing.

Done when every dismissal in the verdict cites its check, every accepted builder claim cites its
verification, and the verdict shows the pre-filing self-check took place. Not done while a
dismissal reads as an opinion, a builder claim is repeated from its summary with no independent
check, or the first rebuttal a fail reason meets is the builder's.

A criterion about a shipped release: check the packaged artifact through install, not the build
tree, per [references/release-artifact.md](references/release-artifact.md).
A simulation cannot prove native behavior. In SDLC see
`${CLAUDE_PLUGIN_ROOT}/skills/checks-that-bite/references/simulated-vs-native.md`.

## Example

Bad (do not imitate): "Criterion 3 passes: the builder ran the tests and they are green." The
builder's claim restated, with no check of its own.

Good (failure): "Criterion 3 requires proof.txt. The file is absent. A green rerun
could confirm current behavior but cannot supply the required record. Fail."

Good (dismissal): "`scripts/util.sh` changed outside the step's files. Read the diff: one
shellcheck quoting fix on a line the step's new call passes through, required for criterion 5.
Not out of scope; dismissing."

Good (steelman): "Draft fail: the new flag is undocumented. Builder's likely rebuttal: the step
names no docs change. Checked the handoff's Do: it does not. Dropped this finding."

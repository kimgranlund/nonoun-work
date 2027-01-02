# Domain intake — the full worked checklist

Run this before drafting anything. Every question below has a wrong-answer failure mode worth
naming, because guessing here costs a rebuilt roster later, not a cheap edit.

## 1. What artifact type is under review?

Name it concretely — "a pull request diff", "a marketing landing page brief", "a product spec" —
never "whatever gets sent in." The artifact type decides what the new convening skill's own
"artifact under critique" argument means throughout its body, exactly as `check-brand-council`
fixes "brand work" as its own artifact type.

**Wrong-answer failure mode:** an artifact type stated too broadly ("any document") produces a
roster with no coherent shared ground — a critic panel needs to agree on what KIND of thing it is
adversarially reading, even while disagreeing about everything else.

## 2. Which role families does the roster need?

Ask: what are the genuinely distinct, real-practitioner points of view a panel for this artifact
type would assemble? Brand's answer was strategy / design / voice — three genuinely different
professional lenses that each catch what the other two structurally miss (`council-rules`'
`references/roster-and-personas.md`, "the blind-spot handle"). A new domain's answer might be
completely different in count and shape:

- **Code review** might split into correctness/security · architecture/maintainability ·
  performance — three lenses a real senior engineering panel would bring.
- **Marketing copy** might split into brand-voice fidelity · persuasion/conversion craft ·
  legal/claims accuracy.

**Wrong-answer failure mode:** inventing role families that are really the SAME lens phrased twice
(the overlap `make-critic` step 2 checks at persona granularity, checked here at family
granularity first) — verify each proposed family would catch a defect the others would miss before
finalizing the split.

## 3. Minimum viable roster size

`council-rules` fixes no number, by design (it is domain configuration). As a floor:

- For a scoped verdict plan for two valid reports from active leads or members. One gives
  only a single reading. A third may settle a severity dispute (`council-rules`'
  `references/severity-and-voting.md`, Eligibility: always the same sub-council, never an advisor).
- A sub-council with only two eligible critics logs every contested severity as **hung**, with both readings
  preserved. State that consequence in the intake summary; there is no other fallback.
- `full` (the union of every sub-council) needs no separate minimum, and it does not cure a short
  sub-council: a two-member lens still has no eligible third when `full` is convened.

## 4. Is a sub-council split earned at all?

One family needs no split. Default to `full`, but seat both critics under one ordinary
token such as `label`. Use that token for the lead declaration and convener mapping too.
`full` selects the active roster and can never be a membership.

## Output of this step

A short intake summary (artifact type, role families with one-sentence justification each, roster
size per family, sub-council-or-not decision) that step 2 of the main procedure (minting the new
convening skill) drafts directly from — never re-derived from memory later in the build.

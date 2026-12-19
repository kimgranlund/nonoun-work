# The guided 2×2 elicitation loop — full mechanism

The `SKILL.md` is the summary; this is the detail. The loop **builds a brand-guidelines section by guided choice**, one domain at a time, accumulating typed choices into a ledger the assembler later compiles into the corpus. The discipline: the model proposes concrete options; the designer chooses + corrects; **code owns the state and the assembly** (structure is mechanized, taste is not).

---

## The walk — six domains, the idea above them

The loop walks `mark · voice · color · type · expression · governance` (brand-decomposer's six rubric-aligned domains; `expression` is the wide rollup — layout, photography, illustration, iconography, motion, product-UI, dataviz, social, marketing, packaging, environmental, co-branding). Above all six sits the **brand idea** from `01-foundation`: every option must trace to it, and the loop refuses to elicit a domain whose options can't descend from a decided foundation (the corpus's load-order rule).

Order: `mark → voice → color → type → expression → governance` (governance last — it codifies what the others decided). The designer can jump to any domain; the ledger tracks coverage either way.

## The 2×2 recipe

For a domain, cross **two of the seven axes** into a 2×2:

`functional↔expressive · product-led↔human-led · quiet↔loud · literal↔metaphorical · premium-restraint↔campaign-loudness · institutional↔conversational · systematic↔organic`

**Default axis pair per domain** (a deterministic default for predictability + resumability; the model may swap a pair *with a stated reason*; the designer may override):

| Domain | Default 2×2 | Why this pair |
|---|---|---|
| mark | literal↔metaphorical × systematic↔organic | is the mark a literal depiction or a metaphor; geometric or organic |
| voice | institutional↔conversational × functional↔expressive | register × how much personality the words carry |
| color | functional↔expressive × restraint↔loudness | is color a UI role or a brand signal; how much of it |
| type | systematic↔organic × functional↔expressive | rational/neutral vs. characterful; workhorse vs. voice-carrying |
| expression | quiet↔loud × premium-restraint↔campaign-loudness | the energy + restraint of the whole expression grammar |
| governance | systematic↔organic × product-led↔human-led | how much process; centralized vs. delegated authorship |

Each quadrant becomes one **design-move card**, generated grounded in (a) the brand idea + prior choices, (b) a **cited exemplar** (name the brand + the mechanism, never copy its assets — per-domain/axis seeds + the citation discipline in [`exemplars.md`](exemplars.md)), and (c) the quality bar for that domain. **No generic options** — every card names a causal mechanism; never "modern/bold/clean," never "on-brand."

### The design-move card (what a quadrant renders as)

```
[B] expressive + restrained
A signature accent on a near-neutral base — one hot color used sparingly as the brand's "tell."
  Why: lets the foundation's "quiet confidence" read while still owning one ownable color.
  Effect: recognition at a glance without shouting; contrast headroom for accessibility.
  Like: Stripe — accent on white (restrained-expressive at scale).
```

## The pick model

Present the 2×2 as a Markdown grid + the four lettered cards, then ask for **one quadrant (A/B/C/D) + free-text comments/corrections**. One quadrant is the primary capture (it keeps the ledger unambiguous + the coherence graph clean). A comment may **amend** the chosen move ("B, but warmer — terracotta") or **request a blend** ("B's base with C's energy") — in which case record the **amended move verbatim** *and* **re-render a refined card for confirmation** before appending, so the ledger faithfully reflects intent. (Whether to support a first-class multi-quadrant "blend" pick is an open question; today a blend is captured as an amended single choice.)

## Capture → the choice-ledger

Append a typed **choice** to the ledger (validated by `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/guidelines_ledger.py"`):

```json
{ "id": "color-r1", "domain": "color", "round": 1,
  "axes": ["functional-expressive", "restraint-loudness"],
  "presented": ["A","B","C","D"], "chosen": "B",
  "comment": "warmer — terracotta not blue",
  "move": { "move": "...", "rationale": "...", "expected_effect": "...",
            "exemplar_evidence": [{"brand":"Stripe","what":"accent on white","why_cited":"restrained-expressive at scale"}],
            "confidence": 0.8 },
  "contributors": [{"who":"designer","role":"chooser","date":"2026-06-20"},
                   {"who":"brand-guidelines","role":"proposer","date":"2026-06-20"}],
  "supersedes": null }
```

**Location:** the ledger lives in the corpus so the assembled docs can `sources:`-cite it — **`00-sources/guidelines-elicitation.json` under the default corpus root `./brand-corpus`** (the same default `file-brand-corpus` + `make-brand-stack` use; pass a path to override). It is evidence — the choices that produced the guidelines. Append-only; a revision sets `supersedes` to the earlier entry id (never rewrite a decision — the corpus write-discipline). Validate after every write: `guidelines_ledger.py validate` (no arg → the default ledger).

## Drill-down

A domain isn't done at one 2×2. Its **capture spec** (the sub-decisions a complete treatment resolves) is the drill-down map: a chosen quadrant spawns a **finer 2×2** within it (e.g. after B "signature accent": warm↔cool × single↔family). Earlier (coarser) choices constrain the finer ones. The capture specs (`guidelines_ledger.py schema` prints the same keys):

| Domain | Capture spec |
|---|---|
| mark | construction · lockups · clear-space · minimum-size · color-versions · misuse |
| voice | register · vocabulary · tone-by-context · mechanics · naming · misuse |
| color | roles · meaning · ratios · light-dark · contrast-accessibility · product-vs-marketing · misuse |
| type | families · hierarchy · pairing · product-ui · accessibility · misuse |
| expression | layout · photography · illustration · iconography · motion · product-ui · dataviz · social · marketing · packaging · environmental · co-branding |
| governance | ownership · approval · contribution · versioning · exceptions · review-cadence |

### Progress: from a direction to a verified domain

A domain moves through five states, computed by `guidelines_ledger.py coverage` from the live ledger:

| State | When |
|---|---|
| absent | no live choice and nothing resolved or deferred |
| direction chosen | a live choice sets the direction; every capture-spec decision is still open |
| in development | some decisions are resolved or deferred, some are open |
| specified | every decision is resolved or explicitly deferred |
| verified | specified, plus a current verification with linked evidence of an application |

- **Resolve:** a drill-down choice names the decisions it settles in `resolves` (keys from the domain's capture spec). A choice without `resolves` sets the direction only.
- **Defer:** append `{"domain", "decision", "reason", "who", "date"}` to the ledger's top-level `deferrals`. A reason is required. Coverage lists deferrals apart from the open decisions, and assembly writes them under "Deferred decisions". A later choice that resolves the decision overrides the deferral.
- **Verify:** append `{"domain", "covers", "evidence", "who", "date"}` to `verifications`. `covers` lists the entry ids the application checked; `evidence` is a non-empty list of `{"application", "link"}`. Validation refuses a verification without a link.
- **Stale:** superseding an entry a verification covers makes that verification `stale`, and the domain drops back to specified until a new verification covers the live entries. A verification of a domain that is not yet specified reports `premature` and does not verify it.
- **Older ledgers:** a ledger written before progress tracking has no `resolves`, `deferrals` or `verifications`; it validates unchanged, and each domain with a live choice reports `direction chosen` with its whole capture spec open (the old report called it `resolved`).

When resuming a round, coverage prints each started domain's open decisions: drill into those next, or defer them with a reason. The frontier is every domain not yet specified.


## Coherence — earlier choices constrain later domains

Choices aren't independent: a loud-expressive color should inform the type + expression options offered next. Each accepted choice can write **coherence edges** into the ledger's `graph` (brand-decomposer's relationship vocabulary — `constrains · supports · contradicts · …`; edge ends are validated to be a real domain or entry id). Before framing a domain's 2×2, run **`guidelines_ledger.py coherence --domain <d>`** — it reports (mechanized) the **prior commitments** the new domain should cohere with, the **edges** touching it, and any **`contradicts`** edges to resolve. Frame the cards to honor the commitments, and **flag** (don't silently forbid) a contradiction. Coherence *informs*; it doesn't railroad — the computation is code, the resolution is judgment. (`--strict` exits non-zero on any unresolved contradiction, if you want it gated.)

## Assembly + scoring (the loop closes)

**Coverage:** `guidelines_ledger.py coverage` reports, per domain, its progress state, open decisions and verification, the deferrals apart, and the frontier (the domains not yet specified). **Assembly:** `guidelines_ledger.py assemble [--out <corpus>] [--apply]` (defaults to `./brand-corpus`) compiles the **live** ledger (supersessions applied) → corpus docs deterministically (no inference in the compile): each domain's choices → its mapped layer doc (`mark`→`03-identity`, `color`/`type`/`expression`→`04-expression`, `voice`→`05-voice`, `governance`→`07-guidelines`), every choice rendered as a typed rule (`must/should/may`, default `should`) with its rationale · effect · exemplar · ledger-trace, each doc carrying `sources:` + `contributors:` frontmatter. It **matches the corpus's flat/folder convention, refuses a mixed corpus**, is **dry-run until `--apply`**, and is **non-destructive**: a hand-authored layer doc is never clobbered, the elicited version goes to a flagged `<name>.elicited.md` sibling (reconcile by hand, or `--force` to replace); re-assembling our *own* prior output is idempotent. Then **`corpus_provenance.py` gates the trace** (verified end-to-end: an assembled corpus passes clean) and **`brand-rubrics`** scores the result. The build loop closes into the provenance + evaluate loops.

**The brand-decomposer seam:** `guidelines_ledger.py card <ledger> [--idea "<brand idea>"] [-o card.json]` projects the live ledger into a `*.brand.json` card matching brand-decomposer's documented shape — each chosen design-move a typed `rule` (truth `proposed`; evidence pointing back at the ledger entry, so it's traced). Grade it with `design-skills:brand-decomposer` (the `nonoun-skills` marketplace) when installed: `brand-spec-check.py lint card.json`. [verified] end to end: a projected card **clears brand-decomposer's operability gate** (well-formed · traced · accessible · complete), with an honest `surfaces[]` incompleteness warn (the elicitation captures directional rules, not surface enumeration). Best-effort to brand-decomposer's shape, not a hard contract; brand-design stays self-contained.

## Relationship to brand-decomposer (parallel, not a dependency)

We MAKE; brand-decomposer GRADES. We mirror its six domains, seven axes, and evidence discipline as **vocabulary** (restated, not imported — it's a different marketplace and brand-design is self-contained), and hand it gradeable output via the optional card-projection seam. We do not re-implement its rubric, schema, or operability checker.

---
name: make-brand-stack
description: >-
  Use for a one-page reading of a brand from its corpus; not organizing the corpus (`brand-corpus`).
  Six tiers (Root, Position, Point of View, Expression, Product, Stewardship), each a cited thesis:
  "give me the brand stack", "executive summary". NOT the corpus export (file-brand-corpus) or
  strategy work (make-brand).
disable-model-invocation: false
user-invocable: true
argument-hint: "[corpus-dir — default ./brand-corpus]"
---

# make-brand-stack

**Codex host:** `${CLAUDE_PLUGIN_ROOT}` below is this plugin's root (two folders above this file) and the `$`-prefixed `ARGUMENTS` placeholder is the user's request text. Claude Code expands both itself.

Produces the Brand Stack: a one-page reading of a brand — six load-bearing tiers, each condensed
from a corpus layer. Distinct from `file-brand` (which exports the *whole* corpus as a
distributable). Posture is editor: condense ruthlessly to one sheet, cite the corpus, never
invent.

Corpus directory: `$ARGUMENTS` (default `./brand-corpus`, the same default `file-brand-corpus` and
`file-brand` use).

## Procedure

1. **Inventory first.** Invoke the `brand-corpus` skill (and the corpus MCP if a corpus is
   configured) to read the real layers (`01-foundation` … `08-evaluation`) — work from what's on
   disk, not memory.
2. **Build the Stack**, following
   `${CLAUDE_PLUGIN_ROOT}/skills/brand-methodology-rules/references/brand-stack.md` — the six
   tiers, the tier↦layer map, and each tier's guards-against filter. For each tier, extract one
   thesis sentence plus a ≤50-word elaboration from its source layer(s); don't restate the whole
   layer. End each filled tier with a visible `Sources:` line naming each document and section the
   decision came from, `<layer>/<file>.md § <section>`, one locator per decision (a tier drawing on
   three documents has three). Equivalent inline references are fine; a layer number alone is not.
3. **Render**, using
   `${CLAUDE_PLUGIN_ROOT}/skills/make-brand-stack/references/brand-stack-one-pager.md` as the
   `{{TOKEN}}`-templated structure (never write to that path itself — it's the bundled template,
   shared by every brand and overwritten on the next plugin update), into
   `<corpus-dir>/brand-stack.md` (the same `<corpus-dir>` the inventory step read). Monochrome,
   text-only, one sheet. Any polish (colour, logo, PDF) happens downstream in a publishing tool,
   never in the template.
4. **Show maturity honestly.** A tier whose layer the corpus hasn't reached → render
   `— not yet defined (layer NN missing)` and name what's missing, with no `Sources:` line, no
   placeholder and no claimed evidence. A Stack with the strategy tiers filled and the rest blank
   is a stage-2 brand honestly shown, not a failure.

## Worked example (fictional; shown here, never in the rendered sheet)

Three tiers of a made-up brand, "Harbor & Pine". The same lines serve the chat form and the
`brand-stack.md` sheet; the `Sources:` line is visible text in both. A single-source tier, a
multi-source tier and an undefined tier:

```
## 1 · Root — the cultural anchor
**We keep honest accounts, the way a harbor ledger does.**
Every mark traces to the tally books the founders kept. The brand rejects ornament that hides how
a thing was counted, and takes its authority from being checkable.
*Sources: 01-foundation/origin.md § Lineage*

## 4 · Expression — the creative system
**One ruled grid, one stamped mark, one plain voice.**
The mark is a cut stamp, never redrawn. Layouts sit on a four-column ruled grid with unfilled
space left visible. Copy states quantities, not moods, in short declarative sentences.
*Sources: 03-identity/mark.md § Shape · 04-expression/layout.md § Grid · 05-voice/style.md § Tone*

## 5 · Product — the promise kept
— not yet defined (layer 06 missing)
```

Root has one locator for one decision (the lineage). Expression has three, one each for the mark,
the grid and the voice. Product names its missing layer and carries no `Sources:` line and no
invented citation. The other three tiers follow the same slots. Each filled tier keeps one thesis
and at most 50 elaboration words; the `Sources:` line is not part of that count.

## Run modes

**Full** (Claude Code / Cowork) — step 3 writes the rendered sheet to `<corpus-dir>/brand-stack.md`
on disk (never the bundled template itself — see step 3). **Project single-context** — no
filesystem to write to: render the one-pager directly in the chat response instead of a file,
disclosed as the degraded substitute; step 1's corpus inventory resolves via `brand-corpus`'s
corpus-resolution ladder (cited, not restated) at its Project-knowledge rung.

## Failure branches

- A tier can only be written by asserting rather than citing the corpus → that's an undone layer,
  not a rendering problem: say so, point at `make-brand` to fix the corpus, then re-render — never
  fill the tier from a wish.

## Done / NOT done

Done when all six tiers are either filled from cited corpus content or honestly marked missing,
each filled tier names its document and section on a visible `Sources:` line (or an equivalent
inline reference), and the sheet stays to one page. NOT done if a tier was filled with asserted,
uncited prose, or cites a layer number alone.

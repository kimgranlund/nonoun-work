---
name: file-brand-corpus
description: >-
  Use to export brand work as a navigable Markdown corpus and site/ viewer; not the layout
  (`brand-corpus`) or plugin/skill/MCP stamp (`file-brand`). For "export the brand corpus", "make this
  brand a shareable site". Needs existing deliverables (make-brand first). NOT the one-page summary
  (make-brand-stack).
disable-model-invocation: false
user-invocable: true
argument-hint: "[corpus dir — default ./brand-corpus]"
---

# file-brand-corpus

**Codex host:** Set `CLAUDE_PLUGIN_ROOT` to the absolute plugin path (parent of `skills/`). The `$`-prefixed `ARGUMENTS` means the user's request. Claude Code expands both.

Run in Bash with Python 3 and the plugin installed. From outside the corpus, replace
`<corpus>` with the requested folder (`$ARGUMENTS`, default `./brand-corpus`).

## Procedure

1. **Check the precondition.** There must be real brand work products to export. If the
   engagement hasn't produced any yet, say so and stop — point at `make-brand`; never invent
   deliverables to fill sections.
2. **Write the corpus.** Confirm filenames. Read existing pages first. Use folder layout only
   (convert flat files separately before adding pages). Keep only real layers:
   - `00-sources/`: raw research, interviews and competitor material, kept verbatim
   - `01-foundation/`: the cultural root, position, point of view, editorial principles
   - `02-positioning/`: territories, category narrative, competitive landscape
   - `03-identity/`: logo system, marks, the visual concept
   - `04-expression/`: color, type, layout, imagery, motion
   - `05-voice/`: tone, naming, messaging, copy patterns
   - `06-product/`: the brand in the product and its moments of use
   - `07-guidelines/`: usage rules, governance, do / don't
   - `08-evaluation/`: audits, reviews, the decision log

   Worked example with a logo:
   ```text
   README.md
   01-foundation/position.md
   03-identity/logo.md
   ```
   For a voice sample instead of a logo use `05-voice/tone.md`, as in step 6.
   Set the README H1 to the brand name for the site title. Each page uses its frontmatter
   `title:` or first H1. Preserve raw inputs and
   attribution in the working corpus. In YAML frontmatter between `---` lines, list
   `contributors:` (who, role, date) and `sources: [00-sources/oven.md]` (actual paths
   from the corpus root, or `[]` for original inputs). Check each strategy claim for a
   note citation or `[assumed]`. Tie voice choices to strategy lines.

   Check § Older export folders first. Create or keep `00-meta/corpus.json` and require exit 0:
   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_lint.py" corpus-init "<corpus>" --convention folder
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_lint.py" --corpus "<corpus>"
   ```
3. **Check sources, then lint.** A failed source check skips lint. Repair the trace and repeat this step. Review warnings.
   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/corpus_provenance.py" "<corpus>" &&
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_lint.py" --tree "<corpus>"
   ```
   Lint exit 0: every file was read, no structural tells. Exit 1: findings, which
   are advisory; surface them alongside the export. Exit 2: incomplete, because a path could not be read
   or there was no Markdown; fix what stderr names and rerun before going on.
4. **Generate the viewer**, in one command:
   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/build_sitemap.py" --init "<corpus>"
   ```
   This builds `<corpus>/site/` and adds a root redirect if absent. Rebuild after edits.
   Optional `reader.config.json` at the root sets a title and card descriptions, e.g.
   `{"title":"Dock Bell","sections":{"01-foundation":"Our position"}}`.
   Private paths (critic name maps, client-notes, private and notes layers) stay outside
   the reader but cause `STOP` and exit 1. **Even without STOP, serving exposes the whole
   root**, including raw sources and hidden files. For STOP or anything unapproved, skip
   to step 6 before serving.
5. **Verify the approved root.** Run `(cd "<corpus>" && python3 -m http.server --bind 127.0.0.1)`.
   Open `http://127.0.0.1:8000/site/`. Check cards, descriptions and page links. In a test
   copy check that `<script>alert(1)</script>` in a page opens no dialog. The reader uses
   jsDelivr for Markdown and DOMPurify. Offline expect escaped text. Stop with Ctrl+C.
6. **Build a clean handoff.** Review page text, citations, contributor names and assets too.
   Replace the example list with approved files only. From outside the corpus run:
   ```sh
   handoff=$(mktemp -d "$PWD/brand-site.XXXXXXXX") &&
   (cd "<corpus>" && for f in README.md 01-foundation/position.md 05-voice/tone.md; do
     mkdir -p "$handoff/$(dirname "$f")" && cp "$f" "$handoff/$f" || exit 1
   done) && python3 "${CLAUDE_PLUGIN_ROOT}/scripts/build_sitemap.py" --init "$handoff"
   ```
   Require exit 0 without `STOP`. Never copy the whole tree, Git data or generated output.
   Review any config before including it. This copy is for viewing only. Repeat step 5 using `"$handoff"` for `"<corpus>"`.

## Older export folders

Earlier versions of this skill wrote five other folders. The manifest check passes on them, but
`corpus_migrate.py`, `corpus_provenance.py` and the layer reads do not see their documents.
`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/corpus_migrate.py" "<corpus>"` names any it finds and exits 1.
Read each document and move it by what it says, not by the folder's name:

| Older folder | Goes to | Decide by content |
| --- | --- | --- |
| `00-strategy/` | `01-foundation/` or `02-positioning/` | root, position, point of view, Canon: 01; territories, category narrative: 02 |
| `01-research/` | `00-sources/` or `02-positioning/` | raw material: 00; a written competitive reading: 02 |
| `02-identity/` | `03-identity/` or `04-expression/` | logo, marks, visual concept: 03; color, type, layout, expression system: 04 |
| `03-voice/` | `05-voice/` | all of it |
| `04-stewardship/` | `07-guidelines/` or `08-evaluation/` | rules, governance, do / don't: 07; audits, decision log: 08 |

Confirm the list of moves with the user, keep file names, never overwrite a file at the target, and fix
`sources:` lines and section keys in `reader.config.json` that name an old folder. Then repeat steps 2 to 4.

## Run modes

Filesystem only. A chat-only Project cannot build or serve the viewer. Say so and stop.

## Failure branches

- No deliverables exist yet → stop, point at `make-brand`; never fabricate sections.
- `brand_lint.py` exits 2: the review is incomplete, whatever findings it printed; never report it as clean.
- `build_sitemap.py` prints `STOP` and exits 1: the reader is built but the root is not shareable; do step 6.
- `build_sitemap.py` finds only private Markdown: it exits non-zero and writes nothing; there is nothing to export.
- Missing or invalid JSON can be silently ignored. Check the configured cards and title, correct the file and rebuild.

## Done / NOT done

Done when the source check passes, lint read every file (report findings), and step 5
passes after the last edit. Identify the approved root to share, including its `site/`
and pages. Never serve or archive a mixed or unapproved root.

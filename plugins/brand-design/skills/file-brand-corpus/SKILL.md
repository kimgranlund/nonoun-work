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

**Codex host:** `${CLAUDE_PLUGIN_ROOT}` below is this plugin's root (two folders above this file) and the `$`-prefixed `ARGUMENTS` placeholder is the user's request text. Claude Code expands both itself.

Lays out a brand engagement's deliverables as a clean Markdown corpus, then generates a
self-contained `site/` viewer beside it.

Target corpus dir: `$ARGUMENTS` (default `./brand-corpus`, the same default `make-brand-stack` and
`file-brand` use).

## Procedure

1. **Check the precondition.** There must be real brand work products to export. If the
   engagement hasn't produced any yet, say so and stop — point at `make-brand`; never invent
   deliverables to fill sections.
2. **Write the corpus.** Author the real deliverables as Markdown into `<corpus>/`, one folder per
   canonical layer (`brand-corpus` owns the layers; include only what exists):
   - `00-sources/`: raw research, interviews and competitor material, kept verbatim
   - `01-foundation/`: the cultural root, position, point of view, editorial principles
   - `02-positioning/`: territories, category narrative, competitive landscape
   - `03-identity/`: logo system, marks, the visual concept
   - `04-expression/`: color, type, layout, imagery, motion
   - `05-voice/`: tone, naming, messaging, copy patterns
   - `06-product/`: the brand in the product and its moments of use
   - `07-guidelines/`: usage rules, governance, do / don't
   - `08-evaluation/`: audits, reviews, the decision log

   Worked example, a three-page export:
   ```text
   README.md
   01-foundation/position.md
   03-identity/logo.md
   ```
   The folder name is storage. The reader orders sections by the `NN-` prefix and shows the rest of
   the name; to say more on a home card, use `reader.config.json` (step 4), never another folder name.

   Give each page a frontmatter `title:` (else its first `# H1` is used). Add `<corpus>/README.md`
   whose H1 is the brand name; it becomes the site title and home hero. Keep the corpus root clean
   Markdown, browsable and diffable on its own.

   A new corpus also gets its manifest, `00-meta/corpus.json`, which records its layout and kit
   version (an existing one is kept), and the check must then exit 0:
   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_lint.py" corpus-init "<corpus>" --convention folder
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_lint.py" --corpus "<corpus>"
   ```
   The manifest check does not look at folder names. For a corpus from an earlier export, see
   § Older export folders first.
3. **Lint what you wrote, before export.**
   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_lint.py" --tree "<corpus>"
   ```
   Exit 0: every file was read, no structural tells (never "this is ready"). Exit 1: findings, which
   are advisory; surface them alongside the export. Exit 2: incomplete, because a path could not be read
   or there was no Markdown; fix what stderr names and rerun before going on.
4. **Generate the viewer**, in one command:
   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/build_sitemap.py" --init "<corpus>"
   ```
   This copies the reader (machinery only, never a bundled example) into `<corpus>/site/`, builds
   its sitemap, and drops a root `index.html` redirect to `site/` if the corpus root has none.
   Re-run it after editing the corpus. Private paths (critic name maps and the client-notes, private
   and notes layers) are never read into the reader. When the root holds any, the command still builds
   the reader, then prints `STOP` and exits 1: go to step 6. Optional polish: a `<corpus>/reader.config.json`
   (`{"title": "…", "sections": {"01-foundation": "one-line description"}}`) sets the site title and
   the home cards' section descriptions.
5. **Verify locally.** `cd "<corpus>" && python3 -m http.server --bind 127.0.0.1`, open
   `http://localhost:8000/site/`. Confirm the home cards list your sections (with descriptions if
   configured), and that a doc containing a raw `<script>` produces no dialog (DOMPurify strips
   it). If step 4 printed `STOP`, do not serve this root at all: do step 6 and verify there.
6. **Share only a clean handoff.** The reader leaves private paths out, but the corpus root still holds
   the originals. If step 4 printed `STOP`, never serve, zip or host that root. Copy the pages and
   assets the user approves, by name, into a new directory outside the corpus and rebuild there:
   ```sh
   handoff="$(mktemp -d)/brand-site" && mkdir "$handoff"
   (cd "<corpus>" && for f in README.md 01-foundation/position.md 03-identity/logo.md; do
     mkdir -p "$handoff/$(dirname "$f")" && cp "$f" "$handoff/$f" || exit 1
   done) && python3 "${CLAUDE_PLUGIN_ROOT}/scripts/build_sitemap.py" --init "$handoff"
   ```
   Read `reader.config.json` before copying it: its text is published. Never copy the whole tree, a
   `.git` folder, or the old `site/`, `index.html` or `reader.html`. Verify the handoff as in step 5; it
   must print no `STOP` and exit 0.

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

**Filesystem-only (Claude Code / Cowork), disclosed — no Project mode.** The output IS a
`<corpus>/` folder plus a generated `site/` viewer on disk (`build_sitemap.py`), and step 5 serves
it over a local HTTP port — none of that maps to a Claude Project's single-context chat. State
this plainly rather than attempting a degraded chat-only export.

## Failure branches

- No deliverables exist yet → stop, point at `make-brand`; never fabricate sections.
- `brand_lint.py` exits 2: the review is incomplete, whatever findings it printed; never report it as clean.
- `build_sitemap.py` prints `STOP` and exits 1: the reader is built but the root is not shareable; do step 6.
- `build_sitemap.py` finds only private Markdown: it exits non-zero and writes nothing; there is nothing to export.
- `build_sitemap.py --init` reports a missing or malformed `reader.config.json` → fix the JSON,
  re-run step 4; the site still builds without it (optional polish only).

## Done / NOT done

Done when the lint read every file (exit 0, or 1 with its findings shown), step 5's verification passes,
and the user knows which directory may be shared: the corpus root when step 4 printed no `STOP`, else only
the clean handoff from step 6. NOT done if a mixed root was served or archived, or if the site was
generated once and never re-run after a later corpus edit: the reader reads the sitemap, not the live files.

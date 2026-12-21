---
name: file-brand
description: >-
  Stamps a brand corpus as a plugin, skill, MCP or repo; not kit design (`context:corpus-kit`), site export
  (`file-brand-corpus`) or layout (`brand-corpus`). Takes a finished or partial corpus to an installable plugin,
  a Claude-chat cloud skill, a standalone MCP, or the corpus repo itself made into its own Claude-ready seat,
  and runs the brand-lint structural check before ratifying. Always asks which form; never defaults. Use when
  the user wants to package, ship, stamp, or ratify a brand as a plugin/skill/MCP/project: "stamp this brand",
  "package the brand as a plugin", "ship this as a skill", "make this brand corpus deployable", "make this brand
  repo answer its own questions". NOT the one-page summary (make-brand-stack).
disable-model-invocation: true
user-invocable: true
argument-hint: "[plugin|skill|mcp] [corpus path] [brand name]"
---

# file-brand

**Codex host:** `${CLAUDE_PLUGIN_ROOT}` below is this plugin's root (two folders above this file) and the `$`-prefixed `ARGUMENTS` placeholder is the user's request text. Claude Code expands both itself.

Packages a finished brand corpus into a shareable, host-appropriate artifact. This is the
mutability-class ratification point — the corpus is treated as an accepted record from here on,
following the same discipline `docs:doc-writing-rules` states for its Ledger mutability class
(ADR/IDR/RDD: append-only, supersede never edit) — once stamped, amend by superseding, never by
silently rewriting what shipped. This skill's output follows that existing contract; it does not
invent separate ratification semantics.

Request: `$ARGUMENTS`, parsed as `[form] [corpus] [name]` (form ∈ `plugin | skill | mcp |
project`). There is no default form.

## Procedure

1. **Ask which shape — always.** Form not named explicitly → stop and ask. `plugin`/`skill`/`mcp`
   each emit into their own folder under `-o <out>` (`<out>/plugin/`, `<out>/skill/`,
   `<out>/mcp/`) and stay pure — the plugin form never carries the cloud-skill or
   standalone-MCP packaging. `project` stamps in place instead, with no `-o`.
   - `plugin` → Claude Code / Cowork: an installable plugin (corpus + a read-only `brand-corpus`
     stdio MCP + a thin brand skill). Bundled snapshot by default; `--linked` points the MCP at a
     live `corpus_dir`.
   - `skill` → Claude chat (cloud): a standard Agent Skill folder (`SKILL.md` + the corpus bundled
     in `references/`, one folder per layer). No MCP, no scripts — cloud can't run local
     processes.
   - `mcp` → standalone deployable MCP: the stdio server + the corpus (bundled or `--linked`) plus
     a `README.md` with the `claude mcp add` recipe.
   - `project` → the corpus repo itself, made a Claude-ready seat: stamps IN PLACE into the
     repo's own `.claude/` — a `<brand>-facts` consult skill reading the live in-repo corpus, an
     `/ask-brand` command skill, `agents/brand-liaison.md` (the judgment surface for cross-session
     perspective asks — see `stamping.md`'s modality-7 contract), and `.mcp.json` wiring. Linking
     to the live corpus is the effective default here (the corpus already lives in this repo);
     `--snapshot` bakes a frozen copy under `.claude/corpus/` instead.
2. **Check readiness.** Invoke the `brand-corpus` skill to assess the corpus's maturity stage. A
   corpus stamps well only once `01-foundation` is decided (stage ≥ 1) — name the stage and what's
   missing. Stamping a stage-1 corpus is allowed, but say so plainly: that's shipping a seed, not
   a brand. Pass the stage you assessed (0..6, from `corpus-architecture.md`'s stage table) to step
   4 as `--stage`; the script records it and never derives it. Confirm the corpus path, brand name
   and stage before writing anything.
3. **Lint before ratifying.** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_lint.py" --tree "<corpus>"`
   (or name the docs about to ship, each path quoted). Exit 0: every file was read and has no
   structural tells, never "this brand is good". Exit 1: findings (archetype language, the
   vision/mission/values template, personas, brand-DNA word-clouds, values stated without trade-offs).
   They are advisory: show them to the user and get an explicit call (fix, or ship with the finding on
   the record) before step 4, rather than silently stamping over them. Exit 2: the review is incomplete,
   because a path could not be read or there was no Markdown; fix what stderr names and rerun, never
   stamp on it.
4. **Stamp it.** `plugin`/`skill`/`mcp`: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_stamp.py"
   {plugin|skill|mcp} "<corpus>" --name "<brand>" --stage <N> -o "<out>"` (add `--linked` for `plugin`/`mcp`;
   `plugin` also takes `--version`). `project`: `python3
   "${CLAUDE_PLUGIN_ROOT}/scripts/brand_stamp.py" project "<corpus>" --name "<brand>" --stage <N>`, no `-o`; it
   derives the repo root from `<corpus>` (override with `--repo-root`), add `--snapshot` to bake a
   frozen copy instead of linking the live corpus.
   A package is stamped once: the script refuses an output folder that already exists and leaves it
   as it was. To supersede a shipped package, stamp into a fresh `<out>` (for example
   `<out>/2026-12-20`, with a higher `--version` for `plugin`) and keep the old one as the record.
   `project` merges its `brand-corpus` server into the repo's `.mcp.json`, keeps every other server and
   key, and can be repeated; it refuses, before writing anything, a file it cannot parse, a
   `mcpServers` that is not an object, a `brand-corpus` entry it did not write, or a file at one of its
   own paths (skills, agent, `.claude/scripts/brand-corpus-mcp.py`, `.claude/PROVENANCE.json`, the
   `.claude/corpus/` snapshot) that it did not write or that was edited since. Show the user the paths it names; never
   move or delete one without their call.
   Every form also writes one provenance record, `PROVENANCE.json`, at the output root (`project`:
   `<repo_root>/.claude/PROVENANCE.json`): `authored_by` (`plugin: brand-design` and its
   `version`), `stamped_with` (`skill: file-brand`, the `form` and its `flags`, such as
   `--linked`), `stamped_at` (UTC date), and `corpus_stage` (the step 2 stage: its `number` and table
   `name`, such as `{"number": 1, "name": "Seed"}`). `--stage` is required for every form; a missing
   or out-of-range value exits 2. The `project` record also holds `files` and `record_sha256`, the hashes
   the next stamp reads to tell an edited file (`stamping.md`). Otherwise it is static data; the output never needs
   brand-design to run, and a newer kit reaches it only through a re-stamp.
5. **Verify the output.** `plugin`/`skill`/`mcp`: `python3
   "${CLAUDE_PLUGIN_ROOT}/scripts/brand_stamp.py" verify "<out>/<form>/<brand>-brand" --form
   <plugin|skill|mcp>` (`mcp`: the folder ends in `-brand-mcp`). `project`: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_stamp.py" verify
   "<repo_root>" --form project`. Either way this is the stamp script's own built-in check
   (self-contained; no external plugins-factory dependency). It also compares the bundled documents with
   `INDEX.md`, both ways, and fails a `--linked` output that carries a corpus. A failure is a finding to fix before
   handing it over, never something to ship past.

## Run modes

**Filesystem-only (Claude Code / Cowork), disclosed — no Project mode.** Every step is
script-load-bearing (`brand_stamp.py`, `brand_lint.py`) and the output IS files on disk (a plugin,
skill folder, or MCP package); a Claude Project single-context session has no filesystem to write
that output to and no way to run the scripts. State this plainly rather than attempting a
degraded chat-only stamp — there is no meaningful in-chat equivalent to "package a distributable."

## Failure branches

- Form not named → stop and ask; never guess (a wrong guess wastes the stamp — the four forms
  target different hosts and runtimes).
- `project` form and `<corpus>` isn't inside a git repo (no `.git` found walking up) → the derived
  repo root falls back to `<corpus>`'s parent; confirm that's the intended root, or pass
  `--repo-root` explicitly, before writing anything.
- `brand_lint.py` reports findings and the user wants to ship anyway → record the decision in the
  response; never suppress the finding to make the ratification look cleaner.
- The stamp says the output folder exists → choose a fresh `<out>`; never delete or empty a shipped package
  to reuse its path.
- The stamp refuses `.mcp.json` → show the user the named conflict; never edit another owner's `brand-corpus`
  entry to get past it.
- `verify` fails → fix and re-stamp into a fresh `<out>`; a failing verify is never handed over as done.

## Done / NOT done

Done when the form was explicitly confirmed, readiness was named, `brand_lint.py` read every file (not exit 2) with its
findings (if any) acknowledged on the record, the artifact stamped, and `verify` passed clean. NOT
done if any of those five steps was skipped or its output silently discarded.

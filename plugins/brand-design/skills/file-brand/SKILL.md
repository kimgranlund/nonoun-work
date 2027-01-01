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
argument-hint: "[plugin|skill|mcp|project] [corpus path] [brand name]"
---

# file-brand

**Codex host:** `${CLAUDE_PLUGIN_ROOT}` is the installed plugin directory (the parent of `skills/`).
Set it in the shell before running the commands. Read the `$`-prefixed `ARGUMENTS` placeholder as the user's request.
Claude Code expands both placeholders.

A stamp records an accepted version. Supersede it with a new release. Never silently rewrite what shipped.
You need a filesystem, Python 3 and the installed plugin scripts. A chat-only session cannot stamp files.

Request: `$ARGUMENTS` as `[form] [corpus] [name]`. Replace angle brackets and their contents in each command.

## Procedure

1. **Confirm the form.** If the user hasn't named one, stop and ask. There is no default.
   - `plugin` for Claude Code or Cowork bundles a snapshot, a read-only stdio MCP and a brand skill.
     With `--linked`, set the plugin's `corpus_dir` to the live corpus on the receiving machine.
   - `skill` for Claude chat bundles the documents under `references/`. No server is needed.
   - `mcp` bundles a standalone stdio server and snapshot. For local setup with Claude Code,
     run the generated README's `claude mcp add` recipe from the package directory.
     With `--linked`, supply the absolute live corpus path for `BRAND_CORPUS_DIR` there.
   - `project` writes directly into the Claude Code repo: a facts skill, `/ask-brand`, a
     `brand-liaison` agent and the server under `.claude/`, with wiring in `.mcp.json`.
     It reads the live corpus unless you request `--snapshot`. Then `.claude/corpus/` is
     frozen even if the generated facts skill calls it live.
2. **Check readiness.** Use the highest consecutive stage reached. For details consult
   `brand-corpus` if installed. You assess maturity. The script only records your number.
   - 0 Empty: no decided foundation. Flag what blocks readiness.
   - 1 Seed: root, position, point of view, tension, customer change and editorial principles
     decided in at most three pages. Say explicitly that this ships a seed. A provisional
     voice sample still leaves it here if positioning territories are missing.
   - 2 Positioned: territories chosen (01 to 02 complete). 3 Identified: visual identity follows 01.
   - 4 Expressed: 01 to 05 form a usable kit. 5 Operational: 01 to 07 complete and in use.
   - 6 Stewarded: reviews in 08 feed back into 01.

   Confirm corpus path, brand name, stage, missing work and destination before writing.
   For `project`, confirm the repo root. Without `--repo-root`, the nearest enclosing Git
   root wins, falling back to the corpus's parent outside Git.
   Review what may travel. Snapshots include Markdown directly in `NN-layer/` or named
   `NN-layer--name.md`, including **raw sources** in `00-sources`, and root token JSON/CSS
   files. The lint tree also reads root Markdown and private notes that snapshots skip.
   Check any manifest `include` entries too. Keep private material out of the handoff.
3. **Lint before ratifying.** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_lint.py" --tree "<corpus>"`
   (or name the docs about to ship, each path quoted). Exit 0: every file was read and has no
   structural tells, never "this brand is good". Exit 1: findings (archetype language, the
   vision/mission/values template, personas, brand-DNA word-clouds, values stated without trade-offs).
   They are advisory: show them to the user and get an explicit call (fix, or ship with the finding on
   the record) before step 4, rather than silently stamping over them. Exit 2: the review is incomplete,
   because a path could not be read or there was no Markdown; fix what stderr names and rerun, never
   stamp on it. If the user accepts a finding, record the decision in your response.
4. **Stamp it.** Use the confirmed stage number for `<N>`.
   - For `plugin`, `skill` or `mcp`, choose an output parent outside the corpus.
     `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_stamp.py" "<form>" "<corpus>" --name "<brand>" --stage <N> -o "<out>"`
     Append `--linked` only for a live plugin or MCP. A plugin also accepts `--version 0.1.1`.
   - For `project`, omit `-o`. Append `--snapshot` for a frozen copy.
     `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_stamp.py" project "<corpus>" --name "<brand>" --stage <N> --repo-root "<repo_root>"`

   A package is stamped once: the script refuses an output folder that already exists and leaves it
   as it was. To supersede a shipped package, stamp into a fresh `<out>` (for example
   `<out>/2026-12-20`, with a higher `--version` for `plugin`) and keep the old one as the record.
   `project` merges its `brand-corpus` server into the repo's `.mcp.json`, keeps every other server and
   key, and can be repeated. It refuses, before writing anything, a file it cannot parse, a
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
   the next stamp uses to detect edits. Keep the record with the artifact.
5. **Verify the output.** Use the built-in check even if the stamp prints a separate
   validator suggestion. No external validator is required.
   - For a package, copy the directory printed after the arrow on the stamp result line
     into `<package>`. For example, Dock Bell becomes `<out>/plugin/dock-bell-brand`,
     `<out>/skill/dock-bell-brand` or `<out>/mcp/dock-bell-brand-mcp`.
     `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_stamp.py" verify "<package>" --form "<form>"`
   - For a project, verify the same repo root used above.
     `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_stamp.py" verify "<repo_root>" --form project`

   Verification checks the bundled files against `INDEX.md` both ways and rejects documents
   in linked packages. Compare the inventory with the intended files too. A clean check
   cannot establish that the receiving host loads the result. Report any untried host.
   On failure, show the finding and fix the cause before stamping again. Use a fresh
   output parent for packages. For projects resolve the conflict with the user in place.

## Done / NOT done

Done when the form was explicitly confirmed, readiness was named, `brand_lint.py` read every file (not exit 2) with its
findings (if any) acknowledged on the record, the artifact stamped, and `verify` passed clean. NOT
done if any of those five steps was skipped or its output silently discarded.

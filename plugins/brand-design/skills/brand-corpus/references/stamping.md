# Stamping a corpus into a distributable

A finished (or partial) brand corpus is **stamped** into one of four forms, chosen by where it will be used. Each is produced by `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_stamp.py"`. Three emit into their **own folder** under `-o <out>`, kept **pure and separate** — the plugin never carries the cloud skill or the standalone-MCP packaging; the fourth, `project`, stamps **in place**, turning the corpus repo itself into a Claude-ready seat. The _judgment_ (is it ready? which form? what name?) lives in `file-brand` and this skill.

## Readiness — don't stamp a snapshot of nothing

Stamp against the corpus maturity stages (see `corpus-architecture.md`). A corpus needs a decided **01-foundation** (stage ≥ 1) to be worth stamping; below that you're shipping scaffolding. Stamping is allowed at any stage, but the stamp should **name the stage**, so the recipient knows whether they hold a seed or a stewarded brand. It does: `file-brand` passes the stage it assessed as a required `--stage 0..6`, and every form records it in `PROVENANCE.json` as `corpus_stage` (the number and its name from the stage table). The script records the stage and never derives it; `verify` checks only the field's shape, since the linked forms carry no corpus copy to re-check. Build down the stack before stamping ahead of it.

## Private layers never leave the maintainer face

Two kinds of corpus material are private and stay in the maintainer's own workspace (the corpus repo, or the `project` form's live in-repo corpus). No stamp form copies them:

- **Critic name maps**: any file whose name starts `.name-map` (`.name-map.md`, `.name-map-*.zip`, …), the real-person attributions behind the named critics.
- **The client-notes, private and notes layers**: a layer whose slug is `client-notes`, `private` or `notes`, with or without an `NN-` prefix, as a folder (`client-notes/`, `03-client-notes/`, `private/`, `04-notes/`) or as flat files (`NN-client-notes--doc.md`, `NN-private--doc.md`, `NN-notes--doc.md`). Client conversations and working notes inform the brand; they are not part of it.

The rule is mechanical and matched on names only. `brand_stamp.py` skips every such path in all four forms, names each one on stderr (`skipped private path …`), and still completes the stamp. `verify` fails any stamp that holds one: the whole output root for `plugin`/`skill`/`mcp`, and `.claude/` for `project` (the repo root keeps its live corpus, private layers included). A linked form copies nothing, so it has nothing to refuse; the MCP server it points at reads the live corpus dir but never lists, searches, or reads a private path (a read answers "not found"). The rule has one home, `_is_private` in `brand_corpus_mcp.py`, which `brand_stamp.py` imports. `file-brand-corpus`'s reader builders load the same rule, so neither the served nor the baked reader holds a private page; the corpus root itself still does, so it is shared only as a clean handoff copy.

## Project-authored skills and agents (`include`)

A project that authored its own brand skills and agents (a project-local council from `make-council`, its role agents, critic personas) names them in the corpus manifest's optional `include` key (see `corpus-architecture.md` § The corpus manifest): `"include": {"skills": [".claude/skills/house-council"], "agents": [".claude/agents/house-chair.md"]}`, paths relative to the project root (the nearest `.git` above the corpus, else the corpus's parent). The project owns them; brand-design stores nothing of them.

- **plugin**: each skill folder is copied to `skills/<name>/` and each agent file to `agents/<name>.md`.
- **skill**: each skill folder is copied to `skills/<name>/` inside the bundle. Agents are not part of a skill bundle: the stamp leaves them out and says so on stderr.
- `mcp` and `project` ignore `include`.

Files git ignores in the project (`git check-ignore`) and every `.name-map*` file (ignored or not, in a git repo or not) are never copied, and each is named on stderr. A skill named like the generated `<brand>-brand` skill, two includes with one name, a missing path, or an absolute or `..` path stops the stamp before it writes anything. `verify` checks that every `skills/*/SKILL.md` and `agents/*.md` in the output has `name` and `description` frontmatter.

## The form is the user's choice — always ask

`file-brand` **always asks** which form; it never defaults. The four target different hosts and runtimes, so a wrong guess wastes the stamp.

|  | **plugin** | **skill** | **mcp** | **project** |
| --- | --- | --- | --- | --- |
| **For** | Claude Code / Cowork | Claude chat (cloud) | self-host / `claude mcp add` | the corpus repo, made its own consult seat |
| **Is** | installable plugin: corpus + the stdio `brand-corpus` MCP + a thin brand skill | a standard **Agent Skill folder** + the corpus bundled in `references/` | the stdio MCP server + corpus + a wiring `README.md` | the repo's own `.claude/` scaffold: a facts consult skill, `/ask-brand`, a `brand-liaison` agent, `.mcp.json` |
| **Local code?** | yes (bin/ MCP) | **no** — cloud can't run a local process | yes (stdio server) | yes (in-repo MCP) |
| **Retrieval** | the bundled MCP | the skill reads its own `references/` | the MCP, once wired | the in-repo MCP, or the facts skill reading the corpus directly |
| **Corpus** | folder-convention snapshot (or `--linked`) | bundled inside the skill (`references/<layer>/…`) | folder-convention snapshot (or `--linked`) | the repo's own live corpus (or `--snapshot` to bake a copy) |
| **Output** | `<out>/plugin/<brand>-brand/` | `<out>/skill/<brand>-brand/` | `<out>/mcp/<brand>-brand-mcp/` | in place: `<repo_root>/.claude/…` + `<repo_root>/.mcp.json` |

`plugin`/`mcp` use the folder convention + the MCP; `skill` bundles the corpus as the skill's own references (sub-folders are fine in a skill — the flat `NN-layer--name` convention is only needed when the corpus goes in as _separate_ claude.ai Project knowledge rather than bundled in the skill). `project` is the odd one out: it never copies the corpus into a separate output tree, because the corpus already lives in the repo being stamped.

## What each folder contains

```text
<out>/
├── plugin/<brand>-brand/          .claude-plugin/plugin.json · .mcp.json · bin/brand-corpus-mcp.py
│                                  corpus/<layer>/… (bundled) · skills/<brand>-brand/SKILL.md
├── skill/<brand>-brand/           SKILL.md · references/<layer>/… (the corpus, bundled in the skill)
└── mcp/<brand>-brand-mcp/         brand-corpus-mcp.py · corpus/<layer>/… (bundled) · README.md (claude mcp add recipe)

<repo_root>/                       (project form — stamped IN PLACE, no separate <out>)
├── .mcp.json                      wires brand-corpus at .claude/scripts/brand-corpus-mcp.py
└── .claude/
    ├── scripts/brand-corpus-mcp.py
    ├── skills/<brand>-facts/SKILL.md    consult skill, reads the in-repo corpus
    ├── skills/ask-brand/SKILL.md        /ask-brand command surface
    ├── agents/brand-liaison.md          cross-session perspective (modality 7, see below)
    └── corpus/<layer>/…                 only with --snapshot
```

## Bundled vs linked (`plugin` and `mcp`), and the `project` default

- **Bundled** (default for `plugin`/`mcp`): the corpus is copied in as a **snapshot** at stamp time — self-contained and distributable. Env `BRAND_CORPUS_DIR=${CLAUDE_PLUGIN_ROOT}/corpus` (plugin) or `$(pwd)/corpus` (mcp).
- **Linked** (`--linked` for `plugin`/`mcp`): no corpus is copied; the MCP points at a **live** corpus dir — `userConfig.corpus_dir` for the plugin, or a `BRAND_CORPUS_DIR` you set for the standalone MCP. What a brand's own team wants.
- **`project` inverts the default**: linking to the live in-repo corpus (no `--snapshot`) is the EFFECTIVE DEFAULT, because the corpus already lives in the same repo the scaffold points at — baking a snapshot of a repo into itself is the non-default case (`--snapshot` bakes a frozen copy under `.claude/corpus/` instead, for a repo that wants a pinned copy rather than always reading its own live working tree).

(The `skill` form has no bundled/linked switch — the corpus _must_ travel inside the skill, since cloud has no MCP.)

## `project` — the corpus repo as its own seat (modality 6)

`brand-stamp project <corpus_dir> --name <brand> [--repo-root R] [--snapshot]` stamps IN PLACE: no `-o`. The repo root is derived by walking up from `corpus_dir` to the nearest `.git` (override with `--repo-root` for an unusual layout). It can be repeated. In `.mcp.json` it owns only the `brand-corpus` entry: other servers and unknown keys stay. Before it writes anything it refuses a file that is not valid JSON (a repeated key included), a `mcpServers` that is not an object, a `brand-corpus` entry it did not write, a `.claude/corpus/` holding files this stamp would not write (a withdrawn document, or a snapshot left behind when linking), and an existing `<brand>-facts` skill, `ask-brand` skill or `brand-liaison` agent that is not the stamp's own unedited text: move or rename that file, then stamp again. The same holds for `.claude/scripts/brand-corpus-mcp.py`, `.claude/PROVENANCE.json` and each snapshot file. The project record holds `files` (the sha256 of the server and of every snapshot file the stamp wrote) and `record_sha256` (of the record itself), so an unedited stamp can be repeated after the corpus changed and an edited one is refused; never edit the record by hand. Stamps from brand-design 0.20.0 and older hold no hashes: their server file and record are still recognised, but a snapshot file that differs from what the new stamp would write is refused, because an edit and an older corpus look alike. Move `.claude/corpus/` away once, then stamp again. This closes modality 6 of the corpus's operating surface — a generated corpus that ships its own `.claude/skills|agents|commands`, able to answer questions about itself without anyone first packaging it as a plugin.

## Cross-session perspective — the modality-7 contract

Modality 7: another fleet agent, from a **separate** Claude Code session, wants this brand's perspective. The static `brand-corpus` MCP is **data-only** — it fetches documents and tokens, it never renders a judgment. Two ways in:

1. **Message the project's own session** (if one is live) and ask the question in natural language — it can read its own corpus and answer with the full context a live session carries.
2. **Dispatch this repo's `brand-liaison` agent** (`.claude/agents/brand-liaison.md`, emitted by the `project` form) — the judgment surface built for exactly this ask: it reads the in-repo corpus and answers with citations, without needing a live session.

Never treat the MCP's `search_brand`/`fetch_brand_section` output as if it were itself the brand's opinion — it is the evidence a judgment (from a live session or `brand-liaison`) would cite, not the judgment.

## Versioning — re-baking is a release

A bundled corpus is a **baked snapshot**, and shipping it is a _release action_: when the corpus changes, stamp again from the source workspace into a **fresh `-o` folder** and **bump the version** (`brand_stamp.py plugin … --stage <0..6> --version 0.2.0 -o <out>/0.2.0`). The three package forms refuse an output folder that already exists, bundled or linked, and leave it byte for byte as it was: the shipped package stays the record, and a withdrawn document cannot survive into its successor. The editable **source-of-truth corpus lives in the consumer's version-controlled workspace** — never inside the plugin (the install cache is read-only). The plugin / skill / mcp artifacts are derived, versioned outputs; the workspace is the canon.

## Sizing the retrieval

Bundle _size_ decides how the brand is retrieved — it is not always "an MCP":

- **Small** — inline reference files + progressive disclosure; the `skill` form (corpus in `references/`, no MCP) is enough.
- **Medium** — the generated `INDEX.md` manifest + many on-demand files (skill), or the bundled grep MCP (plugin / mcp).
- **Large / queryable** — an **indexed** MCP (SQLite / embeddings) so context only ever holds the retrieved slice.

Every bundled corpus now ships an `INDEX.md` (per-layer manifest). The bundled reference MCP does **live grep** over the markdown — fine for small/medium; a genuinely large corpus wants an indexed server (a future `--index` that builds a SQLite/embedding index). The MCP is the retrieval _tier_, not a default for every bundle.

## Cloud limits — why `skill` carries no MCP

Claude chat can run **skills** (with bundled files/sub-folders) and use **remote (HTTP) MCP connectors**, but it **cannot run a local process** — no stdio MCP, no `bin/` scripts, no hooks. So the cloud form ships the corpus _inside the skill_. If you want live MCP retrieval in chat, host the `mcp` form's tools behind an HTTP transport and add it as a connector (the tool contract is identical — see `mcp-wiring.md`).

(Marketplace-distributed plugins' **skills** also surface in Claude chat, so a stamped _plugin's_ skill reaches chat too — only its bundled MCP / bin / hooks won't run there. The `skill` form is just the _self-contained_ chat artifact: it carries its own corpus, with no MCP dependency.)

## After stamping

**Verify first, every form.** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/brand_stamp.py" verify <root> --form {plugin|skill|mcp|project}` asserts the stamped artifact has the structure its form requires before you ship it — plugin: a valid `plugin.json`/`.mcp.json` + the bundled server + the skill; skill: `SKILL.md` frontmatter + a non-empty `references/` corpus **and no leaked MCP/scripts** (the cloud form must stay pure); mcp: the server + the `claude mcp add` recipe — plus a bundled corpus whose files match its `INDEX.md` exactly (documents and token files, nothing missing and nothing extra), a `--linked` output that holds no corpus and whose record agrees with its wiring, a well-formed `PROVENANCE.json` (including `corpus_stage`), no private-layer path (see § Private layers), and a drift check that the bundled `brand-corpus-mcp.py` matches the canonical one. (CI runs `verify` on all three forms; `brand_stamp.py selftest` proves the gate.) Then:

- **plugin**: `validate_plugin.py plugin <out>/plugin/<brand>-brand --strict` (it's authored to pass — the deep validation `verify` complements); then add it to a marketplace or install it. `/plugin-promote` for a hostile read first.
- **skill**: upload `<out>/skill/<brand>-brand/` to Claude chat as a skill — it carries its own corpus.
- **mcp**: run the bundled server's `… brand-corpus-mcp.py selftest`, then follow `<out>/mcp/<brand>-brand-mcp/README.md` to wire it (`claude mcp add`), or host it as a connector.

The factory feeding the factory: brand-design stamps all three; **plugins-factory** is the standard the plugin form is validated against, and `brand-corpus` is its worked MCP exemplar.

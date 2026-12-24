# Wiring the brand-corpus MCP

The `brand-corpus` skill defines the corpus _structure_; this reference defines how to stand up the MCP that reads it, and how to choose its implementation. The bundled reference server is `scripts/brand_corpus_mcp.py` in this plugin (a stamped brand's OWN plugin, per `brand-stamp.py`'s output convention, copies it in as `bin/brand-corpus-mcp.py` — see stamping.md).

## The contract is the format — not the language

An MCP server is a **wire contract**, not a source-file format: JSON-RPC 2.0 over newline-delimited stdio (`initialize` / `tools/list` / `tools/call` / `ping`), exposing exactly these read-only, task-level tools over one corpus directory:

| Tool | Returns |
| --- | --- |
| `list_brand_documents` | the corpus's markdown documents, by layer |
| `search_brand` | `file:line` snippets for a query |
| `fetch_brand_section` | the full text of one document (path relative to the corpus root) |
| `outline_brand_document` | a document's markdown heading outline |
| `get_brand_tokens` | the brand's design tokens (`tokens.json` / `design-tokens.json` / `tokens.css`, at the root or in `04-expression`, folder or flat); a miss names the paths searched |

It is **read-only and path-guarded** (no tool writes/deletes/executes; every path resolves under the corpus root, rejecting `..`/symlink escape) and **scoped to one directory** via an env var — a curated perimeter, not a 1:1 filesystem wrapper. Any language that reads stdin, writes stdout, and parses JSON satisfies this identically; the host cannot tell a Python server from a Node one. **Standardize the contract; pick the language by how you ship it.**

## How the server finds the corpus

The bundled server discovers the corpus from the project it runs in, so no project path has to live in user-scope configuration. It starts at `CLAUDE_PROJECT_DIR` (Claude Code sets it, and the server's working directory, to the project) or else its working directory, walks up to the filesystem root, and at each directory takes the first of `00-meta/corpus.json`, `00-meta--corpus.json`, `brand/00-meta/corpus.json`, `brand/00-meta--corpus.json`. The folder holding `00-meta` is the corpus root. A set `BRAND_CORPUS_DIR` overrides discovery; an empty value or an unexpanded placeholder such as `${user_config.corpus_dir}` counts as unset. With nothing found, the tools answer with what was searched and how to override.

**Codex is different.** Codex starts the plugin's server in the installed plugin's own folder and documents no way for it to learn the open project, so there the server does not search: its tools return a "not configured" error with the setup step. See "Codex: bind the server to the open project" below.

When an override is in force and the corpus lies outside the open project, every answer carries a `Binding:` line saying so. The override still wins. When the open project is unknown (the Codex plugin server), the line says that instead: check that the corpus belongs to the project you are in. A corpus inside the server's own plugin (the parent of the server file's folder, holding a plugin manifest) gets no such line, so a stamped plugin that reads its bundled files answers without one.

## Codex: bind the server to the open project

Do this once per project. Add the server to `.codex/config.toml` in the project root:

```toml
[mcp_servers.brand-corpus]
command = "python3"
args = ["/absolute/path/to/brand_corpus_mcp.py"]
```

The "not configured" answer prints these lines with the real path filled in. Three conditions:

- Trust the project in Codex, which loads a project's `.codex/config.toml` only when it is trusted, then start a new session there.
- Leave out `cwd`. Codex then starts the server in the session's directory and discovery works as above. A fixed `cwd` or `BRAND_CORPUS_DIR` in this file would point every linked worktree at one checkout.
- The installed plugin's path holds its version, so update `args` after a plugin upgrade. A linked worktree needs the file too: an uncommitted `.codex/config.toml` does not reach it, and the plugin's own server then refuses there.

This entry has the plugin server's name and replaces it in that project. That, and the start directory, were read in the Codex 0.166.0 source (`codex-mcp/src/catalog.rs`, `rmcp-client/src/stdio_server_launcher.rs`), not run live.

For one session, start Codex with `BRAND_CORPUS_DIR` set to the absolute path of the project's corpus. Do not export it for the whole shell: it would follow you into the next project.

Without either, read the corpus files directly (rung 2 of [the resolution ladder](resolution-ladder.md)).

## Override env var

- **`BRAND_CORPUS_DIR`**: canonical override. Set to the corpus root (a folder-convention dir, e.g. `…/<brand>/brand`).
- **`BRAND_CORPUS_ROOT`** — accepted as a back-compat alias (hand-wired Node builds have used it). Emit `BRAND_CORPUS_DIR` in anything you generate.

## Choosing the implementation language (default + two gates)

Default to the **bundled Python reference**; branch only when a signal appears.

| Situation | Language | Why |
| --- | --- | --- |
| **Bundled in a stamped plugin** (default) | **Python stdlib** (`bin/brand-corpus-mcp.py`) | zero deps, **no build step**, runs anywhere `python3` is — lowest-friction to drop into a plugin |
| **Published standalone for easy install** | **TS/Node, via npm + `npx`** | `npx -y …-mcp` auto-fetches with no clone/build for the user (Python analog: `uvx`) |
| **Integrates with an existing app codebase** | **match the app** | share its data layer, types, and build (why a brand with a Node app ships a Node MCP) |

The stamp flow assumes Python and asks only two yes/no questions — "does this brand have an app the MCP should plug into?" and "publish it standalone?" — not an open language question each time. Same discipline as component fit: the _primitive_ (it's an MCP) and the _contract_ (these five tools) are fixed; language is the last, cheapest decision.

## The three registration contexts

**1. Bundled in a plugin** (`.mcp.json` at the plugin root), with an optional `userConfig` override (unset, the server discovers the corpus from the project):

```json
{ "mcpServers": { "brand-corpus": {
  "command": "python3",
  "args": ["${CLAUDE_PLUGIN_ROOT}/bin/brand-corpus-mcp.py"],
  "env": { "BRAND_CORPUS_DIR": "${user_config.corpus_dir}" }
} } }
```

**2. Standalone, user-scoped** (available in all projects) via the CLI:

```bash
claude mcp add brand-corpus -s user -e BRAND_CORPUS_DIR="/path/to/<brand>/brand" \
  -- python3 /path/to/brand-corpus-mcp.py
# a Node build instead:  -- node /path/to/brand-corpus-mcp/dist/server.js
```

**3. Published standalone** (no local clone), once packaged:

```bash
claude mcp add brand-corpus -s user -e BRAND_CORPUS_DIR="/path/to/<brand>/brand" -- npx -y @scope/brand-corpus-mcp
```

## Bundle vs share (a P4 call when stamping)

Because only the corpus root differs between brands, a stamped brand needn't ship MCP _code_: it can **co-locate** the ~160-line reference server (self-contained — the default), or point at a **shared** brand-corpus MCP declared as a `dependency`. Co-locate unless you're managing a fleet of brands.

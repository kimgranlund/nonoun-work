# SDLC, Context, Design, Dev Tools, Brand Design, RSI and Code Projects plugins

Seven independently installable plugins, with Codex and Claude Code manifests and marketplace catalogs.

| Plugin | Purpose | Codex invocation |
|---|---|---|
| Context (formerly Progressive Context) | Durable capability contracts, selective context loading, evidence and reuse qualification, context-routing diagnosis, system atlases and ICM workspaces | `$context:context-system` and the other skills in [its guidance](plugins/context/AGENTS.md) |
| SDLC | Tickets, plans, execution, verification and work closure | `$sdlc:sdlc` |
| Design | Adaptive creative teams (`$design:creative-team`), UI design systems, UI construction, UI geometry, UI iconography, UI colors, UI materials, content, interactions, UI kits, UI kit documentation sites (`$design:ui-docs-site`), variant exploration, fill-in worksheets, ship digests, bento showcases, portfolio style frames, SVG figures, inspector jigs, wireframes, design critique, twelve designer agents and five data-visualization director agents (Claude Code only) | `$design:ui-geometry`, `$design:ui-iconographer`, `$design:ui-style-frames`, `$design:wireframe-review`, and the other skills in [its guidance](plugins/design/AGENTS.md) |
| Dev Tools | Machine, repo and harness care: verification loops, flaky gates, testing reviews, port zombies, bare repos, cross-harness plugins, skill report cards, cloud-session setup, app-as-CLI command kernels, a model gateway core, Google Analytics audits, release reconciliation, product metadata audits, picture exports and channel comparisons | `$dev-tools:closed-loop-run` and the other skill names |
| Brand Design | Brand expression (`$brand-design:brand-expression`), Brand strategy, identity and voice: a Muse, a maker and a named-critic council, brand guidelines, corpus tools, eight Claude Code agents and the `brand-corpus` MCP (Claude Code and Codex; Codex needs `BRAND_CORPUS_DIR` set, project discovery there is unverified) | `$brand-design:make-brand`, `$brand-design:check-brand-council`, and the other skills in [its guidance](plugins/brand-design/AGENTS.md) |
| RSI | Council: verified multi-agent deliberation for problems with no cheap verifier, with blind relay among stance-diverse agents, convergence computed by script and dissent kept as a Minority Report; four framer and researcher agents and its hooks (Claude Code only) | `$rsi:council-convene`, `$rsi:council-solve`, and the other skills in [its guidance](plugins/rsi/AGENTS.md) |
| Code Projects | Set up and run a Claude Code project: standing instructions, what to remember between sessions, and the in-repo context agents read before changing code | `$code-projects:instructions`, `$code-projects:memory`, `$code-projects:context` and `$code-projects:transfer`, in [its guidance](plugins/code-projects/AGENTS.md) |

Context works directly in either host. SDLC supports native Codex execution and Claude execution, selected with `SDLC_BACKEND=codex|claude`. [Register predefined Codex subagents](docs/references/codex-role-execution.md#use) separately for each project. See [compatibility and validation](docs/references/plugin-compatibility.md).

## Install

Use `stable` for released plugins. It advances after a release passes its checks. The default branch stays on `main` for development and cloud sessions.

Choose your host and run its commands in a terminal. Replace `design` with the plugin name before the colon in the table above, omitting `$`. Repeat the second command for each plugin you want.

**Codex**

```sh
codex plugin marketplace add https://github.com/kimgranlund/nonoun-work.git --ref stable
codex plugin add design@nonoun-work
```

Refresh later with `codex plugin marketplace upgrade nonoun-work`.

**Claude Code**

```sh
claude plugin marketplace add 'https://github.com/kimgranlund/nonoun-work.git#stable' --scope user
claude plugin install --scope user design@nonoun-work
```

Refresh later with `claude plugin marketplace update nonoun-work`, then run `claude plugin update design@nonoun-work` for each installed plugin. Restart Claude Code to load the changes.

**Switch once from a folder install.** Note which plugins you use. Close sessions using them and save any edits you need from cached copies. For Claude Code, keep the original scope of each item. Replace `--scope user` with `--scope project` or `--scope local` where appropriate, both when removing and when adding it back. The marketplace and plugin can have different scopes.

1. Remove each installed plugin with `codex plugin remove design@nonoun-work` or `claude plugin uninstall --scope user --keep-data design@nonoun-work`.
2. Remove the old registration with `codex plugin marketplace remove nonoun-work` or `claude plugin marketplace remove nonoun-work --scope user`. Keep your checkout.
3. Follow the commands above to register `stable` and reinstall your plugins.

**Unreleased files under a released version?** A refresh can leave those files in place. If already on `stable`, remove the affected plugin as in step 1 and repeat the install command for your host.

Claude Code cloud session or Claude Project thread: the local `/plugin` install above does not reach either one. A plugin enabled only in your user settings is absent from the cloud VM, and so are `~/.claude` skills, memory and user `CLAUDE.md`. To load a plugin there, turn it on for your account at claude.ai (customize, plugins, Add); cloud sessions automatically load the skills you enable there, and cloud threads take MCP tools from your claude.ai connectors. Repo `CLAUDE.md` and `.claude/` travel with the clone, but a Project thread skips repo hooks and `.mcp.json` and can skip repo skills and agents. Not supported by the sources, so [U]: that this marketplace's plugin agents, hooks and the `brand-corpus` MCP load once a plugin is enabled at claude.ai, and that a repo's `extraKnownMarketplaces` and `enabledPlugins` install in the cloud; probe at session start. Sources: [official-docs.md](plugins/dev-tools/skills/claude-code-projects/references/official-docs.md) (what carries over) and [gotchas.md](plugins/dev-tools/skills/claude-code-projects/references/gotchas.md) (what the VM has).

Start a fresh chat after installation. In Codex, type the full `$plugin:skill` name from the table followed by your request. The install commands register the marketplace and enable the plugins in your user configuration.

## Choose how you work with SDLC

**Codex**. Run `$sdlc:onboard` in your repository without a mode. Review the preview before approving setup. Codex has no saved session agent. Setup names the live, hybrid and factory files. Ask Codex to read and follow your chosen file at the start of each session.

**Claude Code**. Run `/sdlc:onboard` in your repository. It asks one question, shows a short preview, and sets everything up after one yes:

- **Live**: you and the session do the work together, one thing after the other.
- **Hybrid**: small things you do together at once; big ones run in the background.
- **Factory**: the session makes tiny corrections at once. Every other change gets a ticket for other agents to build and check.

It suggests one of them and says why. In Claude Code, Live starts with three files, `AGENTS.md`, `CLAUDE.md` and `.claude/settings.json`; your first ticket, or a switch to another mode, adds the rest.

In Claude Code, switch later with `/sdlc:onboard mode live` (or `hybrid`, `factory`), then start a new session.

**Terminal**. Inside your repository, run `SDLC_BACKEND=codex sh <path>/onboard.sh` for Codex or `sh <path>/onboard.sh` for Claude Code. With the plugin installed in Claude Code, `<path>` is `~/.claude/plugins/cache/nonoun-work/sdlc/<newest version>/scripts`. For Codex, find the installed script with `find "${CODEX_HOME:-$HOME/.codex}/plugins/cache/nonoun-work/sdlc" -name onboard.sh` and use the folder containing it for your installed version. In a clone it is `plugins/sdlc/scripts`.

## Issues and pull requests

Report a bug or ask for a feature with the [issue forms](https://github.com/kimgranlund/nonoun-work/issues/new/choose). To contribute a change, read [CONTRIBUTING.md](CONTRIBUTING.md).

## Development

- Run `bash plugins/sdlc/scripts/check.sh` for the SDLC regression suite, or `check.sh --fast` for its quick tier.
- Run `python3 scripts/check-packaging.py` for both catalogs, manifest parity, skill discovery and local links.
- Read [specifications](docs/README.md) for design scope and deferred runtime work.

Native setup, model mappings, and examples: [Codex role execution](docs/references/codex-role-execution.md).

# One repository, several agent harnesses (Claude Code, Codex, Pi)

Keep one canonical copy of instructions and skills, and let each harness find it where it looks. Checked 2026-12-13 against each tool's docs; re-check the linked page before relying on a path.

## Where each harness looks

| | Claude Code | Codex | Pi |
|---|---|---|---|
| Instructions | `CLAUDE.md` only; reads `AGENTS.md` only when no `CLAUDE.md` exists | `AGENTS.md` (or `AGENTS.override.md`), one per folder from the repo root down to the working folder; stops at 32 KiB in total (`project_doc_max_bytes`); extra names via `project_doc_fallback_filenames` | `AGENTS.md` or `CLAUDE.md` in the working folder and the folders above it, plus `~/.pi/agent/AGENTS.md`; turned off with `--no-context-files` |
| Repo skills | `.claude/skills/<name>/SKILL.md` | `.agents/skills` in every folder from the working folder up to the repo root; follows symlinks; user scope `~/.agents/skills` | `.agents/skills` (and `.pi/skills`) from the working folder up to the repo root; extra paths through a `skills` setting; user scope `~/.agents/skills` |
| Skill format | `SKILL.md` with `name` and `description` | Same; optional `agents/openai.yaml` for UI metadata and `allow_implicit_invocation` | Same; `name` is lowercase letters, digits and hyphens, at most 64 characters; `description` at most 1024; a skill without a description is not loaded |
| Setup | Environment setup script; repo `SessionStart` hook | Cloud environment setup script, which has internet and is cached; an optional maintenance script; the agent phase has no internet by default (allowlist only) | No hooks; extensions; asks to trust a project before loading its skills and settings |
| Harness-only config | `.claude/settings.json`, `.claude/agents`, hooks | `~/.codex/config.toml`, `agents/openai.yaml` | `.pi/` settings |

Sources:
- Codex: [skills](https://learn.chatgpt.com/docs/build-skills.md), [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [cloud environments](https://learn.chatgpt.com/docs/environments/cloud-environment), [agent internet access](https://learn.chatgpt.com/docs/cloud/internet-access)
- Pi (npm docs, v1.5.2): [skills](https://app.unpkg.com/@earendil-works/pi-coding-agent@1.5.2/files/docs/skills.md), [settings](https://app.unpkg.com/@earendil-works/pi-coding-agent@1.5.2/files/docs/settings.md)
- Claude Code: [official-docs.md](official-docs.md)
- Format: [agentskills.io](https://agentskills.io/home)

## Layout

1. **Write instructions in `AGENTS.md`.** Make `CLAUDE.md` exactly `@AGENTS.md`. Keep `AGENTS.md` under 32 KiB, and test that.
2. **Keep one real copy of each skill.** It can live in `skills/<name>/` or `.agents/skills/<name>/`.
   - Expose it with relative symlinks in the folders the harnesses scan, e.g. `.claude/skills/<name> -> ../../skills/<name>` and `.agents/skills/<name> -> ../../skills/<name>`.
   - Never copy a skill between folders, because the copies drift.
   - Adapt [templates/test_cloud_setup.py](../templates/test_cloud_setup.py) to check every link folder, so that adding a skill without its links fails.
3. **Write skills to the strictest rules: Pi's.**
   - Names are lowercase with hyphens, at most 64 characters, and match the folder name.
   - Descriptions are at most 1024 characters.
   - The skill body doesn't depend on one tool's names. Where it does, say which tool it means.
4. **Make setup one plain script.** `bash scripts/cloud-setup.sh` should work in any harness.
   - Claude's hook, Codex's setup-script field and a person typing the command all call it.
   - Codex's agent phase has no internet, so every download happens during setup.
5. **Write the start check without naming a tool.** Say "if X is missing, run `bash scripts/cloud-setup.sh`", not "the SessionStart hook installs X". Agents in other tools never see Claude's hooks.
6. **Label configuration that only one tool reads.**
   - Rules every agent needs belong in `AGENTS.md`, not `.claude/settings.json`.
   - Permission denies and hooks are enforcement for one tool only. Back anything critical with a git hook or a test.
7. **Keep `.claude/` and `.agents/` out of `.gitignore`.** Commit symlinks as symlinks (git mode `120000`).

## Unverified

- Whether Pi reads `.claude/skills` or follows symlinked skill folders: its skills doc doesn't say. It does read `.agents/skills`. Probe with `pi` in the repo.
- Whether listing `CLAUDE.md` in Codex's `project_doc_fallback_filenames` works: the mechanism suggests it should, but the docs don't show it. Prefer `AGENTS.md`.
- Windows: symlinks may need Developer Mode, or the checkout may store them as text files (`core.symlinks=false`). If Windows users matter, test a checkout there.
- Skills uploaded through a dashboard (claude.ai, other web apps) don't follow repo symlinks. Upload or enable them there.

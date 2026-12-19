# Dev Tools maintenance

Read [repository guidance](../../AGENTS.md) first. This plugin ships skills for machine, repo and harness care. It has no hooks, subagents, model mapping or SDLC dependency.

| Skill | Use | Source (2026-10-25) |
|---|---|---|
| `closed-loop-run` | Bounded verify, diagnose, repair and learn cycles | `~/.claude/skills/closed-loop-run`; local change 2026-12-02 (T-0927): upstream `updates-log/AGENTS.md` is `updates-log/CONTEXT.md` here (skill-internal note, no host loads it); local change 2026-12-18 (T-1112): `references/verification-ladder.md` adds a worked example for an offline deliverable checked after relocation |
| `flaky-gates` | Decide whether a red gate is contention or a regression | `~/.claude/skills/flaky-gates`; local change 2026-12-18 (T-1110): section 3 is a decision procedure instead of an automatic contention verdict, with `references/diagnose-before-blaming-load.md` and its fixtures and test in `scripts/` |
| `port-zombie-sweep` | Find dev servers that outlived their session | `~/.claude/skills/port-zombie-sweep`; local change 2026-12-18 (T-1113): prevention example `references/owned-lifecycle.md` with runnable `scripts/owned_servers.py` (owned teardown, unrelated-listener control), pointer in the root cause note |
| `git-bare-repo-setup` | Bare clone with sibling worktrees: set up, operate, migrate | `~/.claude/skills/git-bare-repo-setup` |
| `macos-build-and-verify` | Build and visually verify the LG Controls Mac app (project-specific) | `/Volumes/kimba/.codex/skills/macos-build-and-verify` |
| `author-cross-harness-plugins` | One-source plugins for Claude Code and Codex | `~/.claude/skills/author-cross-harness-plugins` |
| `skill-report-card` | Evidence-backed skill performance report cards | `~/.codex/skills/skill-report-card` |
| `claude-code-projects` | Prepare a repo for Claude Code cloud sessions; hand work between local and cloud | `/Volumes/kimba/.claude/skills/claude-code-projects` (2026-12-14) |
| `app-as-cli` | Design, retrofit or audit an app as named commands through one kernel, with every interface a thin client | `/Volumes/kimba/.claude/skills/app-as-cli` (2026-12-14); frontmatter rewritten for routing; group D moved whole to `references/the-doors.md` for the size limit; local change 2026-12-17 (T-1054): lessons from Stemma and NOISE added as `references/policy-gate.md`, `language.md`, `replay.md`, `protocols.md` and a hosts section in `the-doors.md`, with one-line pointers in SKILL.md; local change 2026-12-17 (T-1058): `references/registry.md` (tool names, contract lock, registry file, typed API) and a domain catalog section in `the-doors.md`; Lineage moved whole to `references/lineage.md` for the size limit; local change 2026-12-17 (T-1079): the gesture sentence of `policy-gate.md` names the gesture as a D1 capability; local change 2026-12-18 (T-1111): A4 binds handles on outside targets (`language.md`, targets outside the model) and A2 declares a recording policy (`replay.md`), with pointers in SKILL.md; local change 2026-12-18 (T-1127): A4 splits dispatch and completion checks (`language.md`) and links the runnable simulated host `scripts/stale_target_proof.py` with its two faulty hosts |
| `browser-extension-verify` | Verify an installed Chromium extension from toolbar action to exported bytes, with measured capture scale and a runnable synthetic example | Written here 2026-12-18 (T-1114, #289); the same change shortened the `app-as-cli`, `claude-code-projects`, `skill-report-card`, `git-bare-repo-setup` and `author-cross-harness-plugins` descriptions to fit the description budget. Its check: `node scripts/verify.mjs <scratch>` from the skill folder, `<scratch>` a Playwright project outside the repository; without one it prints `skip:` and exits 0, which counts as unverified |

- `flaky-gates` and `port-zombie-sweep` name each other; keep both here.
- `macos-build-and-verify` is user-only (`disable-model-invocation: true` plus `allow_implicit_invocation: false` in its `agents/openai.yaml`, T-1075): it serves one project at a fixed path. Keep the dev-tools model-visible descriptions under 2,000 characters in total (`scripts/context_review.py inventory`).
- `closed-loop-run/references/ui-feedback.md` is referenced by name from the design plugin (`dev-tools:closed-loop-run`); keep its path.
- A link to a skill in another plugin is written by name (`context:context-fog-of-war` and the file path), never as a relative link.
- Keep each `SKILL.md` under the size limit in `scripts/check-packaging.py`; move whole sections into `references/` instead of trimming them.
- Do not ship `.DS_Store`, `__pycache__`, `node_modules` or dated evidence trees.

For any change, run `python3 scripts/check-packaging.py` from the repository root (identity, skill sizes, relative links) and `git diff --check`. Run a skill's own tests (for example `skill-report-card/scripts/test_*.py`) when its scripts change.

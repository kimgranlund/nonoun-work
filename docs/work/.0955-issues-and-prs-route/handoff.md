---
id: T-0955
title: "Repo and plugins say how to file an Issue or open a PR"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0955-t0955
worktree: ../nonoun-work.worktrees/T-0955-t0955
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A person who finds the repo, or installs any of its six plugins, can see where to report a bug, ask for a feature, or open a pull request, and their report arrives in a useful shape.

## Intent
- Do:
  1. Add `.github/ISSUE_TEMPLATE/bug.yml` and `feature.yml` (GitHub issue forms: a plugin dropdown listing `sdlc`, `context`, `design`, `dev-tools`, `brand-design`, `rsi`, `marketplace or install`; host (Claude Code, Codex, both); plugin version; for bugs: steps, expected, actual, logs), `.github/ISSUE_TEMPLATE/config.yml`, and `.github/pull_request_template.md` (what and why, linked issue, which plugin, checks run, the version-bump and changelog note below).
  2. Add root `CONTRIBUTING.md`: how to file an issue (the two forms), how to open a PR (fork, branch, small change, the checks to run: `python3 scripts/check-packaging.py`, the plugin's own tests named in its `AGENTS.md`, `git diff --check`), that maintainers write the changelog and bump versions at release so a PR does neither, and a link to `AGENTS.md` for how the repo is organized. Add a short `## Issues and pull requests` section to the root `README.md` linking the issue forms and `CONTRIBUTING.md`, and the same one-line pointer at the end of `plugins/brand-design/README.md` and `plugins/rsi/README.md`.
  3. In all 12 manifests (`plugins/*/.claude-plugin/plugin.json` and `plugins/*/.codex-plugin/plugin.json`) set `homepage` and `repository` to `https://github.com/kimgranlund/nonoun-work`, keeping fields already present. Only use fields each host's manifest schema accepts: confirm against `claude plugin validate` (or the Claude Code plugin docs) and the Codex plugin manifest docs or an existing Codex manifest in the repo; leave out a field a host does not accept and say so in the report.
- Non-goals: no `SECURITY.md` or `CODE_OF_CONDUCT.md`; no version bumps; no changelog; no new READMEs for the four plugins without one; no change to `.github/workflows/`.
- Done when: the criteria pass.

## Context
- Repo: `kimgranlund/nonoun-work`, public, Issues enabled. Recent issues #106 to #110 show the reports users file (brand-design, design).
- Repository guidance: `AGENTS.md` (validation table, marketplace parity). Packaging gate: `scripts/check-packaging.py`.
- Issue forms syntax: docs.github.com "Syntax for issue forms". Keep forms short; every required field earns its place.
- Text written for outside readers: plain words, no em dashes, no internal ticket jargon (no `T-NNNN`, no lane talk).

## Acceptance criteria
- `python3 -c "import yaml,sys;[yaml.safe_load(open(f)) for f in sys.argv[1:]]" .github/ISSUE_TEMPLATE/bug.yml .github/ISSUE_TEMPLATE/feature.yml .github/ISSUE_TEMPLATE/config.yml` exits 0 (or the same parse with any available YAML parser), and each form has `name`, `description` and a `body` with the plugin dropdown.
- `test -f .github/pull_request_template.md && test -f CONTRIBUTING.md`, and `grep -q 'CONTRIBUTING.md' README.md`.
- For every one of the 12 manifests, `python3 -c` loading the JSON shows `homepage` (and `repository`, where the host accepts it) equal to `https://github.com/kimgranlund/nonoun-work`.
- `python3 scripts/check-packaging.py` exits 0; `claude plugin validate .` passes if the CLI is available (else report it unverified); `git diff --check` is clean; no em dash in added lines.
- `git diff $SDLC_BASE_SHA --stat` lists only the files named in Do.

## Constraints
- Do not bump any plugin version. Do not touch `.github/workflows/`.

## Outcome

2026-12-10 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L1 (opus) · base: 53e5b6a311b4
- Changed: see commits
- Commits: 3b77cac T-0955: issue forms, PR template, CONTRIBUTING.md, README route and repo links in every manifest; 5b0c4a7 T-0955: record lane T-0955-t0955
- Check: 1 issue forms parse, each form has name, description, body with plugin dropdown: pass
- Check: 2 PR template and CONTRIBUTING.md exist, README links CONTRIBUTING.md: pass
- Check: 3 all 12 manifests carry homepage and repository: pass
- Check: 4 packaging, plugin validate, diff check, no em dash: pass
- Check: 5 diff lists only Do files: pass
- Follow-up: note: plugins/brand-design/README.md: claude plugin validate advises... -> notes.md

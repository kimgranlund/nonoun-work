---
id: T-0954
title: "context-system: public front door covers npmjs.com and GitHub README rendering"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0954-t0954
worktree: ../nonoun-work.worktrees/T-0954-t0954
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`context-system`'s public front door reference tells an author how GitHub and npmjs.com each render a package's README and page, so one README reads correctly on both.

## Intent
- Do:
  1. Add a section `## Where it renders` to `plugins/context/skills/context-system/references/routing/public-front-door.md`, between `## Repository page` and `## Release wording`, and add it to the file's Contents line. Cover, each as one short rule citing its source:
     - npmjs.com shows the README inside the published tarball, so a README fix reaches npm only with the next publish.
     - In a monorepo each published package needs its own README in its package folder; npm never shows the root README for it.
     - How npmjs.com resolves relative links and images (whether the `package.json` `repository` field is used), and the safe default (absolute URLs).
     - Which GitHub-only Markdown npmjs.com does not render (for example `> [!NOTE]` alerts, Mermaid, `<picture>` with `prefers-color-scheme`), and what to write instead.
     - The `package.json` fields the npm page and search show (`description`, `keywords`, `homepage`, `repository`, `bugs`, `license`, `funding`, `files`).
     - GitHub's README location order (`.github/`, root, `docs/`) and the community files shown on the repo page (`CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CITATION.cff`).
  2. Add one row to the `## Checks` table that holds the npm side (for example: the README in `npm pack --dry-run` output is the one meant, and it has no relative link that npm cannot resolve).
  3. Refresh `profile.json` hashes with `python3 -B scripts/refresh_profile.py --root . --profile profile.json` in the skill dir if any listed artifact changed, and note in `plugins/context/AGENTS.md`'s `context-system` row that `public-front-door.md` differs from the MacBook source (T-0954; keep on the next sync).
- Non-goals: no other file in the skill; no changelog; no version bump; nothing written to `/Volumes/kimba`.
- Done when: the criteria pass.

## Context
- Verify every claim against current primary sources before writing it: docs.npmjs.com (package.json, README, publishing), docs.github.com (about READMEs, basic writing and formatting syntax, community health files). Each rule gets a source in the section's prose or a link. A claim you could not confirm is left out, not hedged.
- Keep the file domain-neutral and in its existing voice: short imperative bullets, no em dashes.
- `plugins/context/AGENTS.md` holds the skill's rules and validation line.

## Acceptance criteria
- `grep -n '^## Where it renders' plugins/context/skills/context-system/references/routing/public-front-door.md` prints one line, and the Contents line links `#where-it-renders`.
- The section names `npm pack`, `repository`, `keywords` and `CONTRIBUTING.md`, and links at least one docs.npmjs.com and one docs.github.com page.
- `python3 -B scripts/refresh_profile.py --root . --profile profile.json --check` and `python3 -B -m unittest discover -s tests` (in the skill dir) pass; `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean; the added lines hold no em dash.
- `git diff $SDLC_BASE_SHA --stat` lists only `public-front-door.md`, `profile.json` (if changed) and `plugins/context/AGENTS.md` besides the ticket folder.

## Constraints
- No em dashes. The reference stays under the packaging size limit.

## Outcome

2026-12-10 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L1 (opus) · base: 25b6f06b7c0a
- Changed: see commits
- Commits: 7d3b134 T-0954: public front door says how npmjs.com and GitHub render a README and package page; fac6ede T-0954: record lane T-0954-t0954
- Check: 1 heading and Contents link: pass
- Check: 2 section names npm pack, repository, keywords, CONTRIBUTING.md and links docs.npmjs.com and docs.g...: pass
- Check: 3 checks: pass
- Check: 4 diff scope: pass

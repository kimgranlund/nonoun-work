---
id: T-1430
issue: 821
title: "dev-tools: Connect and migrate a custom domain managed in Cloudflare"
type: feature        # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
budget_usd: 30
---

## Goal
Give Claude and Codex one explicitly invoked Dev Tools skill for connecting, migrating, diagnosing and recovering a Cloudflare-managed hostname.

## Intent
- Do: Read the host configuration and zone, plan the smallest change, then guide an authorized cutover and recovery.
- Non-goals: Worker deployment, zone transfer, automatic production writes and storage of credentials.
- Done when: A GitHub Pages subdomain with wildcard fallback gets a dedicated record. Repeating the plan leaves it alone. A collision or a changed record stops the write. Both local hosts can invoke the skill.

## Context
Nowind moved from a GitHub project path to a custom domain. The skill must preserve the parent wildcard and distinguish Cloudflare DNS from the actual host. Include provider notes for GitHub Pages, Cloudflare Pages and Vercel. Run the offline tests in the skill directory and the repository packaging checks.

## Constraints
- Files: `plugins/dev-tools/skills/cloudflare-domain/SKILL.md`, `plugins/dev-tools/skills/cloudflare-domain/agents/`, `plugins/dev-tools/skills/cloudflare-domain/references/providers.md`, `plugins/dev-tools/skills/cloudflare-domain/scripts/plan.py`, `plugins/dev-tools/skills/cloudflare-domain/tests/test_plan.py`
- Shared: `plugins/dev-tools/AGENTS.md`, `changelog.d/`

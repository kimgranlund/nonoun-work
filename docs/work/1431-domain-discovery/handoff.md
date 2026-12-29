---
id: T-1431
issue: 822
title: "dev-tools: Verify a domain migration and search discovery with a Nowind regression"
type: feature        # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1430]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
budget_usd: 30
---

## Goal
Prove a migrated site works at its public URL and separate search discovery from indexing. Use Nowind as the first regression case.

## Intent
- Do: Check DNS, HTTPS, old links, page identity, canonicals and the sitemap. Document Search Console verification, submission and resumption. Exercise a sanitized Nowind fixture offline and the live site read-only.
- Non-goals: No production mutation in tests, duplicate sitemap submission, automatic indexing requests or publication of account data.
- Done when: The offline checks catch an old canonical, failed redirect, duplicate URL and a bad robots signal. The opt-in live check reports what it actually observed. Both skill installations run the same tests.

## Context
The Nowind migration at https://nowind.nonoun.io/ had 167 public URLs, one forward and six excluded pages at launch. Keep this baseline separate from defaults for other sites. Run the offline tests and the live Nowind recipe from the skill directory.

## Constraints
- Files: `plugins/dev-tools/skills/cloudflare-domain/scripts/verify.py`, `plugins/dev-tools/skills/cloudflare-domain/references/discovery.md`, `plugins/dev-tools/skills/cloudflare-domain/tests/test_verify.py`, `plugins/dev-tools/skills/cloudflare-domain/tests/nowind.json`, `plugins/dev-tools/skills/cloudflare-domain/plugin-tests.json`
- Shared: `plugins/dev-tools/AGENTS.md`

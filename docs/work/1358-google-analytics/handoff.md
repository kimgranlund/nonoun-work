---
id: T-1358
issue: 737
slug: google-analytics
title: "dev-tools: add a google-analytics skill for GA4 setup, consent and report verification"
type: feature        # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1358-t1358
worktree: .worktrees/T-1358-t1358
budget_usd: 60
---

## Goal

Create `dev-tools:google-analytics` so a project can decide what to measure and prove that consent and events work in its pages. Start with a read-only audit and return evidence and next steps for each metric.

## Intent

### Do

- **Phase 1: Audit and measurement planning.** Inventory existing tags, consent controls, properties, streams and reports. Map each product question to a metric, event, trigger, allowed parameters and decision. Flag gaps and duplicates.
- **Phase 2: Instrumentation and consent verification.** Reuse browser tests to check initial load, accept, decline, reload and withdrawal. Inspect requests, cookie scope and cleanup, duplicate events and privacy disclosures. Use intercepted requests or isolated fixtures for synthetic actions.

Phases 3 to 6 (configuration, dashboards, processed data, the full second project) wait for a later ticket, by the maintainer's decision of 2026-12-27. The search console skill (#742) waits as well.

### Non-goals

No advertising integrations, background monitoring, release or deployment changes, or extension and plugin telemetry. Filing this ticket grants no production write access.

### Done when

1. [Element Capture](https://kimgranlund.github.io/element-capture/) is the **first acceptance test**. From the code and the public page, a read-only audit lists the tag, the consent control and every event with its trigger and parameters. It names events that are wired but have no control on a page.
2. A consent test with intercepted requests covers first load, accept, decline, reload and withdrawal. Declined consent sends nothing. A planted wrong event name and a planted duplicate are each reported.
3. A second project uses the same steps with its own event plan. Repeat audits leave both projects unchanged.
4. No number from a report is claimed. Run every check that needs no login on both projects. A fact behind a login counts only from a dated note that the maintainer supplies. Without one it is listed as "unverified", with the exact step that would check it. The ticket closes when the maintainer has accepted that list. A fixture may prove a fault case, but never replaces the second project.

## Context

Element Capture showed Realtime activity before standard reports populated. Later, headline totals matched detail reports while one source card remained empty. Treat these as separate checks. Prefer supported GA4 Admin and Data APIs with authorized access, then signed-in UI checks for unsupported operations.

## Acceptance criteria

- [ ] 1. A read-only audit lists existing tags, consent controls, properties, streams and events with trigger and parameters, and names events that are wired but have no control on a page. It maps each product question to a metric, event, trigger, allowed parameters and decision, and flags gaps and duplicates.
- [ ] 2. A consent test with intercepted requests covers first load, accept, decline, reload and withdrawal, with cookie scope and cleanup. Declined consent sends nothing. Each of the five has a case that is red without it.
- [ ] 3. A planted wrong event name and a planted duplicate event are each reported.
- [ ] 4. First project, Element Capture: the audit and the consent test run on the public page with every measuring request intercepted, so none leaves the machine.
- [ ] 5. Second project, pool-hall, with its own event plan: the same steps run. A repeated audit leaves both projects unchanged, shown by a comparison before and after.
- [ ] 6. No number from a report is claimed. What is behind a login is "unverified" with the exact step that would check it, and the report collects these for the maintainer.

## Constraints

- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- In Bash calls use full literal paths, for your own files and in what you report.
- Work on throwaway clones in the scratch folder, never in the project itself. One of the two projects has a private repository: use only its public pages, and put no private content into this repository.
- Phases 1 and 2 only. No traffic to production, no account, no key.
- This skill starts by itself when a request fits, so its description needs room. The maintainer approved raising the limit for the visible descriptions of `dev-tools` again. Raise it by what this skill needs and no more.
- Files: `plugins/dev-tools/skills/google-analytics/**`, `README.md`, `scripts/context_review_probes.json`, `plugins/dev-tools/skills/*/SKILL.md` (descriptions only)
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`
- Keep credentials, private analytics exports and visitor data outside version control. Exclude personal information, captured content and sensitive URLs from events. Never send synthetic traffic to production. Request separate approval for production changes.
- Verification: run `bash plugins/sdlc/scripts/check.sh --fast`, document the exact fixture test command and attach a sanitized report for each acceptance project. Record access gaps explicitly.

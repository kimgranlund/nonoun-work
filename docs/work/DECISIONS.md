# Decisions

Standing maintainer rulings and open caveats for this repository. Per-ticket follow-ups stay in `NOTES.md`.

## Standing maintainer rulings

- 2026-10-09: maintainer decision (T-0419): conductors may refresh managed blocks of docs/**/AGENTS.md in their own repo under the narrow rule in `plugins/sdlc-lite/skills/onboard/SKILL.md` (Standing authorization). Anything else (root AGENTS.md, template change, new file, `--force`, other repos) is reported to the maintainer with the diff.
- 2026-10-10: maintainer decision: the L4 full-chain cost replay (docs/reports/2026-10-09-l4-full-chain-cost-replay.md, verdict: allow chunked solo for L3/L4 with at most 4 chunks) stays a report; no build ticket. Revisit when a solo run is priced (K-001) and n is above 2. The scope-vs-tests lint (T-0416) and the delta verifier (T-0417) were both decided "do not build".
- 2026-10-17: maintainer decision: the tests-gate pilot (T-0496) ends; every ticket keeps one independent verifier, and `tests_gate: pilot` is removed from `.sdlc/config`. The T-0530 (`.sdlc` root in lanes.py) and T-0467 (overlap definitions) caveats are dropped as unused paths.
- 2026-12-14: maintainer decision: a `messages.py` older than T-0926 that refuses `CONTEXT.md`-stamped messages is not supported; T-0976 already makes `list` skip a message it cannot read, so no further work.
- 2026-12-14: maintainer decision: the onboard standing refresh rule covers managed blocks in `docs/**/INDEX.md` and the `sdlc:routes` block of the root `AGENTS.md` as well as `docs/**/CONTEXT.md` (T-1009).

## Lean work records (maintainer decisions 2026-10-13)

- 2026-10-13: maintainer: objective is to complete the task, update the ticket, and hand off a clean merge-ready worktree, with minimal documentation. A closed ticket keeps `handoff.md` plus an Outcome section (what changed, checks run, verdict). Attempt and dispatch JSON, `runs.jsonl`, `base-sha` and `skips.md` move to a gitignored runtime folder; cost reports read it locally.
- 2026-10-13: maintainer: stop by default: filer drafts (PR body, changelog), dated `docs/reports` files per ticket, side files in task folders (`process-deviations.md`, `refusals.jsonl`, `red-checkpoint.jsonl`, `hints.md`), and any file a role or skill writes at the top of `.sdlc/` or the project root (fleet-retro answers go in a message). `docs/reports` stays for releases and retros.

## Decisions (maintainer, 2026-10-14, /ask)
- Codex live named-agent exchange (T-0507, T-0316): deferred past 0.23.0, stays UNVERIFIED in release notes.
- ui-designer per-mode write gate: declined until a mis-edit is observed. Superseded on 2026-12-23: a hook holds the rule (T-1301).
- `/compact` `--write-handoff` live check (T-0465): left off for now.
- Daily sdlc reports post unattended to `kimgranlund/nonoun-work` as GitHub issues, one per new finding, with metrics plus evidence excerpts; credential-shaped lines are dropped, repeats deduped, at most 3 new issues a run (2026-12-11; T-0993, T-0994).
- Folders sdlc writes get typed ICM files (`CONTEXT.md`, `INDEX.md`, `INSTRUCTIONS.md`, `CONTRIBUTING.md`) instead of nested `AGENTS.md` + `CLAUDE.md` pairs; host files stay only at the repository root, and the root `AGENTS.md` (imported by `CLAUDE.md`) declares every subfolder entry file, so routing starts there; built as one ticket, not spec-first (2026-12-11; T-0996, supersedes the keep-the-router recommendation in `docs/specs/repo-onboarding/icm-layout.md`).
- Tickets move to GitHub Issues: an issue is the ticket, labels carry its fields, `tickets.py` works through `gh`; the closed ticket folders stay in git as history, no bulk import; built after T-0996 (2026-12-11; T-0997).
- Main is pushed to GitHub (fast-forward) after every landing, not only at releases, because Claude Code Project cloud threads start from the default branch; a ruleset (`protect main and wip/main`, id 29326923) blocks other pushes, updates and deletions on both branches, with repository admins bypassing (2026-12-11; supersedes keep-main-local from T-0554).
- Cost has no dollar target: the maintainer runs on Ultra subscriptions, so goals do not cap dollars per ticket; cost rows stay as a measure (2026-12-10, /charter).
- `corpus_upgrade.py` keeps its dry-run default, with `--apply` for the real run, matching `corpus_migrate.py` (2026-12-10).
- The factory may comment on and close this repository's own GitHub issues without asking each time, such as posting a ticket's test results (maintainer, 2026-12-19).
- Write areas are on in this repository since 2026-12-23, with up to 4 writers and `check.sh --fast` plus the changed design checks as the land gate; the plugin default stays off (maintainer; [the live test](../planning/sdlc/write-areas.md#proof-before-defaults)).
- A landing may skip its second gate run when only the ticket's own records changed since the first, and `lanes.py finish` with and without a ticket becomes one path; the `fanout.py` commands stay (maintainer, 2026-12-23; T-1303, T-1306, [the plan](../planning/sdlc/landing-refactor.md)).
- `ui-designer` gets a hook that lets it edit only in generate mode (maintainer, 2026-12-23; T-1301, supersedes the 2026-10-14 line above).
- After 1.0.97 a release holds 3 or 4 finished tickets; a slow ticket moves to the next one. Each tag still needs its own yes (maintainer, 2026-12-29).
- A release may reuse a browser check that passed when nothing it reads has changed; every fifth release runs all of them (maintainer, 2026-12-29; T-1428, built after 1.0.97).

## Decisions (maintainer, 2026-12-30, the open choices of the notes)

The questions, their choices and the evidence are in `docs/reports/2026-12-30-open-choices.md` (T-1518). The answers:

1. "Separate the roles": the base is fixed before the work (T-1530), and the chair of a council judges without names (T-1534).
2. "Extend the checks": a check lost inside a test is named (T-1531), and `ship-digest` is tried in the browser with a real day (T-1535).
3. "Clear handover": reserved files stay reserved until the workspace is closed (T-1532).
4. "Warn and go on": a failed clean-up after a finished ticket stays a warning. No change.
5. "Only who booked it": booked time belongs to the session that booked, with today's limits (T-1533).
6. "Whoever starts it": the model of a design review stays the caller's. No change.
7. "Keep today's safeguards": for brand material from outside the project. No change.
8. "Only when you ask": the assistant does not suggest an input request by itself. No change.

Also on 2026-12-30: installs follow the releases through a branch `stable`, which moves only when a release is published (#805, T-1414, `docs/reports/2026-12-30-install-follows-release.md`).

Also on 2026-12-30, from the two cost reports (T-1413, T-1420):

- "Yes, builders only (Recommended)": the solo agents of the plugin keep their prompt cache for one hour. Checkers keep five minutes. One builder tries it here first.
- "Yes, a note (Recommended)": a rule that is only missing in the builder's report is a note when the checker has seen its case fail. A rule without such a case still fails the check.

Also on 2026-12-30, two new skills:

- "Yes, assign it (Recommended)": an outside contributor builds the skill for the chat between a person and an app's agent (#1084). The pull request gets the full check and merges only after a separate yes.
- "Yes, merge it (Recommended)": the skill `cross-repo-review` (#1085, T-1558) joins the context plugin.
- "Yes, merge it (Recommended)": the key tool and the Google Analytics set-up guide (#1118, T-1561) join dev-tools.

Also on 2026-12-30, for `product-metadata` (#786):

- "Yes, optional (Recommended)": the picture commands of part two (T-1403) may use Pillow. The audit keeps running without any install, and a machine without Pillow reports the picture tests as not run, never as passed.
- "Element Capture (Recommended)": the real example of part two. It is tried on a private copy, and nothing from it goes into this repository.
- "Once, after part three (Recommended)": one round of paid fresh sessions in Claude and Codex for the whole skill, after T-1404. The number of sessions is told before the start. Until then the release report says that this is not tested.
  - Done on 2026-12-31 with 14 sessions, 7 in each host. The round is used up. The result is in #786.

On 2027-01-02:

- "Yes, cut 1.0.103 (Recommended)": once the first joined batch is in main and the Linux check is green. It covers the tag, one paid Linux check, the release and moving `stable`. It does not cover 1.0.104, or going on while a check stays red.
- "Only WSL 2 (Recommended)": on Windows, SDLC supports only WSL 2 and says so. Plain Windows stops with a clear message (T-1654).
- "Fix tiny things at once (Recommended)": a Factory session corrects a typo, a rename in one file, a config value or an obvious one-line fix itself. Every other change gets a ticket. The texts that promise a ticket for every change are repaired (T-1756).
- "No, keep asking me (Recommended)": agents go on writing with the owner's GitHub account, so an answer counts only in the session where the owner gives it (T-1634).

## Live caveats and open decisions

- T-0519 note: the Pareto read behind the 2026-10-12 model decisions comes from third-party Artificial Analysis summaries, is unverified, and has no copy in `docs/reports/`; no replay ran.
- T-0520 note: The live run used the legacy `run.sh` Claude branch. The generated `ui-designer-L<n>` agents, the sub-agent dispatch path, and the Codex host have no live evidence.

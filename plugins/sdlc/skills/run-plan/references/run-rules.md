# Run rules

Run in the project root. In commands substitute the quoted plan path for PD and the installed `${CLAUDE_PLUGIN_ROOT}/scripts` directory for SCRIPTS. Short script names mean `python3 SCRIPTS/<script>`. Claude Code provides Agent, SendMessage and completion notifications. Use the host adapter elsewhere. GitHub ticket operations (including creation, claims and release) need GitHub access and explicit authorization before running.

## Routing table

| Signal | You do |
|---|---|
| `plan_done.py` exit 0 (last line `plan done`) | Stop and report. Set nothing; the records already say done |
| exit 4 (`stopped: ...; resume: ...`) | Report and end. Once the cause is fixed run `python3 SCRIPTS/plan_done.py resume PD` with the installed path (the default hint assumes a source checkout), then restart the same goal. Never delete state |
| exit 2 (`plan defect: <rule>`) | `plan_done.py stop PD --reason "plan defect: <rule>"`, then end |
| exit 1 | Read the items before the repeated deciding line. Take the first open ticket whose dependencies are done. Never rebuild for a missing verdict, hold, KPI or upsert failure. Stop with its text if there is no prescribed action |
| `dispatch.py prepare` or `fanout.py prep` exit 2, 4 or 5 | Stop with the printed words as the reason (a refusal, a budget stop at 80 percent, the solo-lane gate). Never run `budget.py ack` |
| `steps.py next` prints a stop, a plan defect, or `recurring` | One replan: `plan_done.py replan PD --reason R`, then dispatch the planner as printed by `dispatch.py prepare planner L3 <handoff>`. The second `replan` call refuses and stops the run |
| A merge conflict, an inherited red, a limit (rate, weekly, three 529s in a row) | `plan_done.py stop` with the words, then end |
| A command outside the plan's Authorization (push, tag, publish, `onboard.py setup`, an external write) | Do not run it. `plan_done.py stop` with the command as the reason |

## Preflight, once per session

1. Verify `git rev-parse --show-toplevel` matches the plan repository. Stop on mismatch. Check the plan's gate commands and write paths, including Do, ticket scope and generated files. Two steps can edit one product file in sequence even with empty Upserts. The validator rejects duplicate Upserts owners. Stop for a corrected plan on that error.
2. `python3 SCRIPTS/plan_check.py plan --file PD --run` exits 0. A non-zero exit is a stop.
3. `python3 SCRIPTS/tickets.py --root .sdlc check` exits 0.
4. Run `python3 SCRIPTS/dispatch.py recover --root . --open` once, then `python3 SCRIPTS/dispatch.py status <folder>` on existing open ticket and step folders. Stop on `over-budget:` or a time budget refusal. Reconnect to a live agent with SendMessage and wait, never prepare a duplicate. Check branches and stop state below before replacing any interrupted attempt.
5. Print the front matter `driver:` and the model you are running; warn when they differ. Say the plan's Authorization in one line.

## The loop

1. `python3 SCRIPTS/plan_done.py PD`. Print its output unchanged at every step boundary: the stop hook reads it from the transcript. Branch on the table above.
2. For the selected step, check the recovery rules below before creating, claiming or dispatching anything.
   - `ticket: new <type> <slug>`: reuse the ticket matching that slug (including a numbered folder) on restart. Only when absent run `python3 SCRIPTS/tickets.py --root .sdlc new <type> <slug> "<step title>"`, then copy the step's Do and Acceptance criteria into the new handoff once and set its front matter `size:` to the step's `level` and `status: ready` (the template defaults to `size: L2` and `status: proposed`, and `steps.py lane` and `plan_done.py` read both). When the project settings (the block in the root `AGENTS.md`, else `.sdlc/config`) have `ticket_store: github`, publish only an unpublished handoff with `python3 SCRIPTS/tickets.py --root .sdlc push <id>`. `verify` stays in the plan doc, which `plan_done.py` reads; do not copy it to the ticket. A handoff a role has read is frozen; never edit it.
   - An existing ticket: leave its handoff alone.
   - `python3 SCRIPTS/budget.py set --usd <cap number> <ticket folder>`.
   - If this run already owns the claim, skip the claim and its commit. Stop on another owner.
   - Claim it (`status: claimed` and `claimed_by: claude <date>` in the handoff front matter) with `python3 SCRIPTS/tickets.py --root .sdlc claim <id> --by claude`; on release or stop, only for your own claim and within Authorization, run `python3 SCRIPTS/tickets.py --root .sdlc release <id>`. Both set the front matter and regenerate the roadmap in either store, and with `ticket_store: github` they also hold or drop the remote claim ref. Commit only the changed handoff and generated roadmap on the current branch (`git add -- <handoff> <roadmap>`, then `git commit -m "<id>: claim" -- <handoff> <roadmap>`). Never stage all state or push. A solo base ahead of the remote default branch blocks prep when that branch exists. Report the refusal and stop.
   - Read the route from `python3 SCRIPTS/steps.py lane <ticket folder>`. The script records the lane.
3. Dispatch with the existing path, one step at a time:
   - Run `python3 SCRIPTS/fanout.py prep <name>=<ticket id> --gate "<cmd>"` with the approved project checks (repeat `--gate`). Stop if missing. Claude needs `.claude/worktrees/` ignored. Keep the printed land command and integration name.
   - Solo on Claude: spawn the printed Agent fields including isolation and background mode, omitting an absent name. Wait for completion. Run `python3 SCRIPTS/dispatch.py advance --agent-id <id> <dispatch_file>` to record the result. Use the returned agent id. For the solo dispatch file use `dispatch_file` or replace the final `.md` of `result` with `.dispatch.json`. Follow printed TaskStop calls and review or verifier JSON the same way. A ticket has no step directory. Follow `next: close` only after required checks. If L1 has `verify: required` and no verifier was dispatched, get the level from `python3 SCRIPTS/steps.py verifier-level <ticket folder>`, then `dispatch.py prepare --solo-model <solo model> --tree <host worktree> verifier <level> <handoff in that tree>`, spawn and advance it.
   - For a chain use the printed tree command, follow `${CLAUDE_PLUGIN_ROOT}/skills/chain/SKILL.md` in that tree through `steps.py next`, then use the printed commit command. Skip the filer.
   - Close a step only through `land`. Run the printed land command on success. Confirm `merged`, then run `python3 SCRIPTS/fanout.py settle <integration>` in the original checkout. This fast-forwards the current branch locally so the next step sees the changes and closure. Stop on any refusal, conflict or failed close. Exit 0 with `integration kept` means the target advanced. Leave open lanes intact and use a fresh `--integration` and `--lanes-dir` outside the repo on the next prep.
   - Use one step at a time. At most three independent steps may run together only with known disjoint writes and satisfied dependencies. Prepare together, land each, then settle once before the next group. Never parallelize writers of the same file.
4. Follow the recorded result, including printed stops even on exit 0. A verifier that died is dispatched again and is never counted as a fail (`steps.py next` prints `reverify`). A verifier `fail` goes back to solo once with the findings; a second fail is a stop. A solo that reports no diff possible because the step's (red) criterion already passes is a plan defect stop that names the commit that built it; the driver never closes that ticket itself.
5. After a step settles, run `python3 SCRIPTS/plan_done.py PD --records-only` (exit 3 means records OK, never done), then go to step 1.

## Records and what you never do

- Records are only what the scripts write: attempt records, `runs.jsonl`, results, `skips.md`, and the plan's state file through `plan_done.py stop`, `replan` and `resume`. Hand-write no JSON and no verdict.
- State lookup: each plan doc keeps its own stop and replan count in `plan-state.<plan file name>.json` in its folder's records dir (`order.py records-dir <plan folder>`), so two plans in one folder never share them. `plan_done.py` reads that file first, else a legacy `plan-state.json` (records dir, then beside the plan) when no other plan doc (a `.md` with `driver:` front matter) shares the folder; the next `stop`, `replan` or `resume` moves it to the keyed file. A legacy file two plan docs could own is refused (`plan defect: state-ambiguous`, exit 2, file untouched): move it by hand to the owning plan's keyed file, then rerun.
- You edit no product file. A ticket's change is made by the sub-agent the dispatch names, in its worktree.
- You never choose or change a verifier model or level; `dispatch.py prepare` keeps the verifier off the worker's family.
- You never ask a person and never call `AskUserQuestion`. A missing input is a stop with state written.
- Unattended runs keep roles in the foreground (`SDLC_HEADLESS=1`). Only the interactive driver uses background notifications.
- A new idea becomes a new ticket, not a larger step; write it as one line to the notes file and move on.
- A recurring finding (the same criterion with the same root cause) is a replan of the plan, never a level bump.

## Resuming after a crash

Run the same `/goal` after checking any recorded stop. Inspect `git worktree list`, `git branch --list 'worktree-*'`, `git log --all --oneline --grep '^<ticket id>: '`, the report and dispatch records. If already merged and closed on integration, settle first and rerun the condition. For a finished solo on a confirmed branch continue with missing verification and land, never rebuild. Stop on WIP, dirty or uncertain ownership. Only a clean interrupted attempt with no work left behind gets fresh preparation.

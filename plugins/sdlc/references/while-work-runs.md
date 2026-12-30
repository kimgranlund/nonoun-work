# While work runs

How a session run by `factory`, `hybrid` or `live` moves the next work forward while roles run, keeps readers and writers apart, and leaves no finished worktree behind (T-1319). No hook enforces this page. Each rule ends with the modes it is for; "all" means all three.

Write areas, verdicts and what `finish` stops on are explained in [worktrees.md](worktrees.md).

## Use the wait

When every running role, check and landing is out of your hands, prepare what comes next, in this order:

1. Land finished work first. Nothing below goes before a lane that can land. (factory, hybrid)
2. Reread the next ticket against the code as it is now. Correct a criterion that has become wrong or that no command can prove, and note the facts its builder would otherwise look up. (factory, hybrid)
3. Build the proof a later approval needs. For a ticket that only moves code, that is a script that compares the old file with the new ones. Try it on a copy with planted mistakes: it must report each one. (factory, hybrid)
4. Draft the release report outside the checkout, one row per ticket, with `PENDING` where no result exists yet. (factory, hybrid)
5. Give a long read, such as notes left by past checks, to one read-only agent on a cheaper model. Bring back a short ranked list, never the raw pile. (all)
6. Ask for an approval as soon as its evidence exists, not when the work already stands still. (all)

With no ticket waiting, prepare nothing, and say so in no more than one line. (factory, hybrid) In `live` the user's next ask is the next work: prepare nothing they did not ask for. (live)

The limits:

- During a landing, change nothing in the main checkout: no edit, no commit, no ticket. (all)
- Do not touch a lane while its verifier works, nor a script that a running role uses. (all)
- Keep drafts in your scratch folder. Apply them between two landings, several in one commit. (factory, hybrid)
- Start no heavy test run when the load average (`uptime`) is near the core count (`getconf _NPROCESSORS_ONLN`). (all)
- Run at most one preparing agent at a time. (all)
- Waiting gives no new authority. A paid call, a push, a tag, a new ticket or a widened ticket needs the same approval as at any other time. (all)

## Quiet time

For a release or measurement, `gate_lock.py quiet book --name WHO --reason WHY --until +1h` reserves the queue. Only the session that booked and its helpers can start queued jobs during that time. They share `CLAUDE_CODE_SESSION_ID` or, if unset, `CODEX_THREAD_ID`. Other sessions wait even with the booking ID. Jobs already running finish normally, including jobs admitted by an older version. (all)

When booking without either session ID, save the private ID printed once by `quiet book`. Use it for `run --booking ID -- <command>` and `quiet release ID`. Neither `quiet list` nor `status` can recover it. Quiet time applies only to jobs queued through `gate_lock.py run`. (all)

## Readers and writers

- One writer per lane, and at most `max_writers:` of the project settings (the settings block of the root `AGENTS.md`, else `.sdlc/config`) at once, 4 without that line. `lanes.py open` holds this limit only with `write_areas: on`; without it, count them yourself. (factory, hybrid)
- Start no new writer while a finished lane waits for a check or a landing. (factory, hybrid)
- Readers are not limited in number; only the preparing agent above is. Start a role that only reads as a reader: a read-only role such as `scout` or `verifier`, or a read-only search agent, never a builder. (all)
- `dispatch.py record` prints a line when files changed while a reader ran:

  ```text
  dispatch.py: changed in the tree while 0001-scout-L1 ran, by it or by another writer: 1 file: stray.txt
  ```

  It does not say who changed them. Find out who changed them before you land, merge or commit anything: look at the files, their uncommitted changes and the latest commits, and ask the other sessions in that tree. If you cannot tell, name the files to the person. (all)
- `lanes.py finish` stops when a ticket loosens a check, or when main's own checks refuse a changed gate file. Show the person the lines it printed and let them decide. `--approved "<who: why>"` takes only the person's words, never your own reason. An approval for the first stop does not cover the second. (factory, hybrid)

## Clean up

Do steps 1 to 3 at session start and after the last landing of a group. (factory, hybrid)

1. Preview the lanes, and read each `remove:` line with its owner:

   ```sh
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lanes.py sweep
   ```

   In this preview both lanes have landed (temporary paths shortened):

   ```text
   kept first: locked: codex
     keep: path …/demo.wt/first | branch codex/first | tip 9971733374ef | target main | owner codex | reason locked: codex
   would close second (ancestor)
     remove: path …/demo.wt/second | branch codex/second | tip df4a842c87fc | target main | owner codex | reason complete, clean and unused; the tip is in main
   ```

   Only `second` is on the removal list. A finished lane still under its own lock stays on `keep:`. If `first` is yours and its work has ended, run `lanes.py close first` from the main checkout. Leave another session's lock alone.

2. Then remove what the preview named:

   ```sh
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lanes.py sweep --apply
   ```

3. Do the same with the temporary trees of ended runs, the preview first:

   ```sh
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/wtroot.py sweep
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/wtroot.py sweep --apply
   ```

`lanes.py sweep --apply` has no filter by owner: it removes every lane of the repository that is landed, clean, unlocked and older than `lane_min_age_hours:` (2 without that line). A newer one shows as `recent` and goes at a later clean-up. When a `remove:` line names another session that may still run, do not apply. Close your own lanes by name instead, as `live` does. (factory, hybrid)

`live` cleans up its own lanes only, at session start and after the user merged one. It may read the previews, runs neither `--apply`, and closes each of its lanes by name (live):

```sh
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/lanes.py close <lane>
```

Remove nothing that has uncommitted or unmerged work, that another session or the host owns, or that a script refuses. Do not get past a refusal with `--force`, `--discard` or a removal by hand. Name the path and the printed reason to the person. (all)

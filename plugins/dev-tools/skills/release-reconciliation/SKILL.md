---
name: release-reconciliation
description: "Check what is really released: compare source, receipt, dashboard and public page per store. NOT for building or publishing."
---

# release-reconciliation

Answer one question for each channel (a store, a registry, a release page, a website): what can people get today, and how do we know? The result is one dated table per channel, the discrepancies, and one next safe action with its owner.

## Rules

- **Read only.** Do not build, upload, submit, publish, change a listing or start a monitor. Work on a fresh clone, not in the project's own folder.
- **Only a channel's own public page shows that the channel is public.** A version in the source, a receipt or a dashboard does not. Two builds can carry the same version.
- **Channels do not vouch for each other.** An approved extension says nothing about its companion plugin. A page that needs both waits for both.
- **Each value names where it was read and when.** What was not read is "unverified", with the step that would check it. Never fill a gap from another source: a new build does not stand in for the submitted archive.
- **A fact behind a login counts only from a dated note** by the person who looked. Do not ask for a password or a key.
- **A refusal is not an answer.** For 403 or a login prompt, stop. Record the status, `from` and `read` only. Public availability is unknown.
- **Keep private things out.** No receipts as files, no mail addresses, no paths from somebody's computer. Write the values you compare, nothing else.

## Steps

1. **List the channels and use what the project has.** Look for its release notes, publishing workflow, release checklist, and any check or monitor of its own. Read the last result of a monitor. Do not start a second one. Name what you did not look at.
2. **Read each source** with [the reading guide](references/reading.md): what each one proves, the commands, and how to rebuild a timeline.
3. **Write the record.** Copy [the example](examples/record.json) outside the project. Remove every sample fact, including unused channels and pages. Fill in only what you read. Use `step` for a missing fact’s next check.
4. **Compare.** In Bash set `record` to your copy’s absolute path. From this skill’s folder with Node 22 or newer:

   ```
   node scripts/reconcile.mjs "${record:?set record first}"
   ```

   It reads that one file and opens no address. It ends with 0 for no discrepancy, 1 for discrepancies and 2 when it cannot judge the record. A 0 can still have unverified facts, so report their number too.
5. **Check each discrepancy** at its source before you report it. For a revision mismatch, verify both commits in the clone. Replace `<inputs>` in the printed `git diff` with the quoted build input paths.
6. **Report** the tables, the discrepancies, the timeline if one was asked for, and the unverified list. The maintainer accepts that list or sends dated notes for it. Then read again: facts that can change count for `maxAgeDays`, 7 if the record does not say.

## The record

| Field | What to write |
|---|---|
| `asOf` | Comparison day. Use YYYY-MM-DD for all dates |
| `channels[].item` | Store ID shared by receipt and listing. Give each channel a unique `id` for `needs` |
| `source`, `build`, `artifact` | Source needs a revision (include version if known). Record build inputs and kept archive digest as `sha256:hex` or `sha512:hex` |
| `receipts[]` | One entry for each submission, with the revision it was built from if it is known |
| `dashboard` | `state` is draft, in review, approved, published, rejected or taken down. Approved but not released yet, which Chrome calls staged, is approved. `rollout` is the percentage |
| `public` | `status` is the number the page answered. `installable` says whether a signed-out person is offered the install |
| `monitor` | The last result of the monitor that exists |
| `pages[]` | Each link, picture, reviewer sample and support page. `needs` lists the channels it depends on, `[]` for none |
| `from`, `read` | Where and on which day. Without them a value does not count. A page is read at its `at` |

`says` is "available" or "coming". A page that tells people to use the thing, and does not say that it is not out yet, says "available". The verdict for each page follows from that: "blocked" while a channel it needs is not shown to be public, and "look again" once all of them are.

## Platforms

`dev-tools:chrome-extension` (`references/release.md`) and `dev-tools:figma-plugin` (`references/publishing.md`) say more about those two, if they are installed. Without them this skill still compares both. It then lacks the checks of the package itself: permissions, files and plugin ID.

The record is also the form in which to hand a release over to somebody else, or to a new repository: it holds the values, their places and their dates, and the next reader can run the same comparison.

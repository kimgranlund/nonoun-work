# Project status page

The person should never have to search GitHub for what waits on them. Every project keeps one **Project status** page, made at setup, with **Waiting on you** at the top, and rebuilt at fixed points so it cannot quietly go stale. A rule that says "keep a status page" is not enough: in practice nobody makes the page until setup does.

## What is on it, in this order
1. **Waiting on you.** Every item the person must act on, oldest first, each with a direct link and one line on what the action is ("Add `<person>-approved` to PR 541: changes the settled-decisions table"). Three kinds:
   - PRs labelled `waiting-on-<login>` (section 5's label), with how long they have waited.
   - Open questions: decision cards and worksheet items not yet answered, linked to the card or the worksheet.
   - Anything else blocked on the person: a ruleset to import, a secret to add, a connector to sign in to.
   When nothing waits, the section says "Nothing is waiting on you" and the time it was checked, so an empty list is never mistaken for a broken one.
2. **In flight.** Open PRs with their lane, owning thread and check state; PRs labelled stale are marked.
3. **Recently merged.** The last seven days, one line each.
4. **Decisions recorded.** The last few answers, each linked to its decision record.
5. A footer stamp: built at (ISO time), from which default-branch commit, and the saved search `is:open is:pr label:waiting-on-<login>` as a link, so the person can check GitHub directly if the page ever looks wrong.

The page is a view, not a home: every item links to where the fact lives (the PR, the card, the decision record). The `waiting-on-<login>` label on GitHub stays the source of truth for PRs, so even a stale page never hides one.

## Created at setup
After approval, complete setup as follows. For an offline trial, link a local preview (for example `docs/status.md`) from both entries. Mark it as a preview and leave publishing, pinning, labels, scheduling and live proof pending.
1. Publish the **Project status** artifact, using the project's artifact kit if it has one. Rebuild it from data (a script or the same query each time), never by editing the last version by hand.
2. Pin it where the person sees it first.
3. Link it from the instructions ("Status: <link>") and from the root entry file or its Facts list, so a fresh session finds it without asking.
4. In the GitHub checkout, set `login` to the GitHub username of the person. If the label is missing, run `gh label create "waiting-on-$login"` with authenticated GitHub CLI and issues write access.
5. Set up the daily digest below.

When an older project has the rule but no page, the next thread that touches the instructions builds it before anything else.

## When it is rebuilt
The coordinator (or whichever session owns status) rebuilds the page at each of these, without being asked:
- A PR opens, merges or closes, or gains or loses `waiting-on-<login>`.
- A question goes to the person (decision card or worksheet), and when they answer it.
- A thread ends having done any of the above; the memory skill's end-of-thread audit includes it.
- The person asks.

Each new ask is also sent to the person once, as a single short message with its link. The page collects them; it does not replace the first notice.

## Daily digest (report only)
A scheduled task, run once each morning in the person's time zone. It changes no code, settings or labels.
- It lists what still waits on the person, oldest first, with links, and says how long each has waited.
- It reads the page's footer stamp and the newest PR or decision event. It opens with **Status page missing** if there is no page, or **Status page stale** if the stamp is older than the newest event, so the owning session rebuilds it.
- If nothing waits and the page is current, it says so in one line and stops.

## Proving it
- Route test (`code-projects:context`, stage 3): the question "What is waiting on me right now?" must reach the page's link from the entry files, with no search of GitHub.
- Once at setup, open a throwaway PR that the gate holds for the person, and check that the label appears, the page lists it, and both clear when the PR closes.

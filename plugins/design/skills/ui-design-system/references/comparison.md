# Compare guides and end with a plan

Use this to decide what a guide should build next by looking at mature guides for other products. The result is a short, ordered plan. It is not a score, and the peers' size or polish is not a finding.

## Recipe

1. Name the target guide, its users and two or more peers. Say how the peers' audiences differ from yours.
2. Write three to five tasks a real user of the target would bring. Give every guide the same tasks in the same words.
3. Record one observation per guide and task: revision or working copy, host, kind of evidence, and what happened. Add rows for the target product where a gap could be in the product rather than the guide.
4. Turn the observations into findings. For each one, cite the target's own evidence, classify the gap, and say what transfers and what the target must choose for itself.
5. Turn accepted gaps into passes. Order them by user impact, then by dependency. Make the first pass one that can be checked with nothing else built.
6. Write down what you skipped and why, and what stays open. If the request was read-only, stop there: the plan is the deliverable and no file changes.

**Kinds of evidence.** Use the one that matches what you did.

| Kind | Meaning | Can support |
|---|---|---|
| Live | You operated a running build that is not the public release, such as a working copy | Behaviour of that build |
| Published | You used the release the public gets, and named its version | Behaviour of that release |
| Frozen preview | You saw a screenshot, a recording or a static specimen | That the state is documented, and nothing about behaviour |
| Source only | You read the code or data and did not see it run | That something is written, not that it works or shipped |

Mark anything you could not open as **unverified**, with the reason. It counts neither for nor against that guide. Source for a release you did not inspect leaves the release unknown.

**Kinds of gap.** Missing in the guide, missing in the product, already present, untested, or inapplicable. Only the first two can become a pass, and a gap in the product goes to its owner. An untested item needs an observation first.

**Keep out of public output:** private paths, unreleased work, and the peers' artwork, text and code. Describe a technique in your own words.

## Worked example

All three products are made up, and so are the observations. The target is the guide for Fernhill, a notes editor whose guide is read by its own designers and engineers. Osier is a peer with a public guide for outside developers. Marlpit is a peer whose guide needs an account, though its source is public. The request was read-only.

The tasks:

- **T1** Find Undo from the label people see.
- **T2** Share a link to the "save failed" state.
- **T3** Inspect a switch at its actual size.
- **T4** Go from a colour token to a component that uses it.

### Observations

| Id | Guide or product | Task | Revision | Host | Evidence | Result |
|---|---|---|---|---|---|---|
| O1 | Fernhill guide | T1 | Working copy at r418 | Desktop browser | Live | Searching "Undo" finds nothing. The record is called "History control" |
| O2 | Fernhill guide | T2 | Working copy at r418 | Desktop browser | Live | No failure state, so nothing to link to |
| O3 | Fernhill product | T2 | r418 | Desktop app | Live | With the disk full, a "Save failed" message appears |
| O4 | Fernhill guide | T3 | Working copy at r418 | Desktop browser | Live | The switch is shown only at 200% |
| O5 | Fernhill guide | T4 | Working copy at r418 | Desktop browser | Live | The token page links to each component that uses it |
| O6 | Osier guide | T1 | 5.2 | Desktop browser | Published | Searching "Undo" opens the command's record |
| O7 | Osier guide | T2 | 5.2 | Desktop browser | Frozen preview | A captioned picture of a failed save. Retry cannot be pressed |
| O8 | Osier guide | T3 | 5.2 | Desktop browser | Published | A 1:1 button shows the switch at actual size |
| O9 | Osier guide | T4 | 5.2 | Desktop browser | Published | The token page lists its components |
| O10 | Marlpit guide | T1 | Commit 9c1e04 | None, not run | Source only | Records carry a list of visible labels |
| O11 | Marlpit guide | T2 | Commit 9c1e04 | None, not run | Source only | A route accepts a state name |
| O12 | Marlpit guide | T3 | Release 2.0 | Not opened | Unverified | Needs an account |
| O13 | Marlpit guide | T4 | Release 2.0 | Not opened | Unverified | Needs an account |
| O14 | Osier guide | Seen during T4 | 5.2 | Desktop browser | Published | A theme builder recolours every component |
| O15 | Fernhill product | Seen during T2 | r418 | Desktop app | Live | One fixed theme, with no theme setting |

Osier's failed save (O7) gets credit for documentation only. It does not show that failure or retry works. Marlpit release 2.0 is unknown on all four tasks, because O10 and O11 come from source and nobody opened the release.

### Findings

| Id | Finding | Evidence | Gap | What transfers | What Fernhill chooses |
|---|---|---|---|---|---|
| F1 | Readers cannot find a command by its visible label | O1, against O6 | Missing in the guide | Search by visible label | Its own labels, taken from its menus |
| F2 | The failure state exists in the product and cannot be found or shared | O2 and O3. O7 and O11 suggest approaches and prove no behaviour | Missing in the guide | A link that opens a named state | Its own message, wording and recovery |
| F3 | Readers cannot judge a control at the size people use | O4, against O8 | Missing in the guide | A 1:1 view | Which sizes and densities to show |
| F4 | Token to component already works | O5 | Already present | Nothing needed | Nothing |
| F5 | Osier has a theme builder and Fernhill has no themes | O15, against O14 | Inapplicable | Nothing | Nothing |
| F6 | Marlpit's state links may work well in use | O11 only, release 2.0 not opened | Untested | Nothing yet | Nothing yet |

### Plan

| Pass | Finding | User impact | Depends on | Scope | Deliverable | Done when |
|---|---|---|---|---|---|---|
| 1 | F1 | High: every reader starts by searching | Nothing | Commands in the Edit menu | Visible labels added to those records and to search | Searching "Undo" in the guide opens "History control", and a made-up word finds nothing |
| 2 | F2 | High: failures are reviewed from memory today | Nothing | "Save failed" only | A linkable state, labelled as a simulation unless it runs the product's own code | The link, opened in a new window, shows the same message and wording as r418 |
| 3 | F3 | Medium: size mistakes surface late | Pass 2, for links to a state | Switch and button | A 1:1 view beside the enlarged one | At 100% browser zoom, the switch in the guide measures the same as in r418 |

Pass 1 can be verified alone: its check needs only the guide and its search box, and neither later pass.

**Skipped.** Osier's theme builder (F5). Fernhill has one fixed theme, so its readers have no theme to build. Reconsider if the product gains user themes.

**Not planned.** F4 needs no work. F6 waits until someone with an account opens release 2.0, and no pass depends on it.

**Still open.** Fernhill has no approved logo or wordmark. Both the comparison and the plan leave that as it was: a peer having a logo page is not a reason to choose one here.

The comparison ends with this plan. Nothing in the guide or the product was changed.

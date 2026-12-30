# From differences to advice

## Four verdicts

| Verdict | Use it when | Evidence |
|---|---|---|
| `deliberate` | somebody chose it and wrote down why | the decision |
| `harmful` | somebody was hurt by it: a defect, lost time, a wrong action | the failure, not a guess about one |
| `contradictory` | two binding rules can't both be followed, in one repository or in one that ships rules to another | both rules |
| `harmless` | none of the above | the difference |

- When two fit, take the stronger one: `harmful` before `contradictory`, and both before `deliberate`. Say the other in `reason`.
- Look for a decision before you call anything a fault: decision records, closed issues, commit messages and comments. Ask the owner when a difference looks chosen but nothing says so.
- A difference between two repositories is not a contradiction by itself. It is one when the same person, agent or program must follow both rules in the same work.
- "Could confuse people" is a guess. Call it harmless and say what you would watch for.

## Three kinds of advice

- **`keep`:** the usual advice for `deliberate` and `harmless`.
- **`default`:** new work does it one way, and nothing old is rewritten. Good when there is no failure but a choice comes up again and again.
- **`change`:** something existing gets changed. Say the cost: files, saved data, users' scripts, recordings, paid runs.

To advise a change against a recorded decision, fill `reopens` with what is new since then. "I would have chosen differently" is not new.

## What misleads

- **The majority.** Projects copy from each other. Three with the same habit may be one choice, copied twice. Look at the history before you count.
- **The most polished one.** A long rule nobody checks can be weaker than a short one with a test.
- **A number without its unit or day.** Say what was counted, how and when.
- **Words that only look alike.** Compare what a term means in each project, not how often it occurs.

## The second reader

Give a fresh reader the finding's claim and its evidence, not your reasoning. Ask them to open every reference, read around it, and look for one thing that would prove the finding wrong. Put who did it in `reread_by`. If nobody else can, reread it yourself after the other findings and write `same reader`, so that the weakness is visible.

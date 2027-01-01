---
name: cross-repo-review
description: >-
  Compare two or more repositories on one topic with the same questions, checked evidence and past decisions, then
  say what to keep, share or change. Use for "are our projects consistent", "what should these repos borrow from
  each other", shared standards across projects. NOT for naming or structure inside one repo (context-system),
  one diagram of a system (system-atlas), a code review, or making the changes.
---

# Cross-repo review

Ask every repository the same questions, prove each answer, and judge the differences only after you know which were chosen on purpose. The result is advice, and a prepared text for each repository that should do something. It changes no tracked file, branch or commit in any of them.

## Start small

Two or three repositories and at most 15 questions. More only when the first round shows that the questions work. One reader can do a small review alone. With more, use one reader for each repository if your host can start them.

## Steps

`review.py` stands for `python3 scripts/review.py` in this skill's folder.

1. **Frame.** Write down the one decision this review should make easier, the repositories, and which of them are private. Ask the person only for what you can't find out. Make a review folder from `templates/review.json`, outside all of the repositories, or in a folder inside one that Git ignores. Nothing is written anywhere else. Run `review.py pin`.
2. **Choose the questions.** Copy a pack from `packs/` to `questions.json` in the review folder and delete what the decision doesn't need. For a new topic write your own in the same form. Ask how something is done, never whether it is good.
3. **Read decisions and plans first.** In each repository look through decision records, open and closed issues, and the history for this topic. Without this step you will advise something that the owner has already refused or already planned.
4. **Capture.** Answer every question for every repository in the form of [references/format.md](references/format.md). For other readers use [references/reader-brief.md](references/reader-brief.md).
5. **Check.** Run `review.py check`. It opens every quote at the pinned commit, runs every search again, and refuses a search whose control finds nothing. Then run `review.py table`.
6. **Judge.** Read the table row by row and write `findings.json` by the rules in [references/judging.md](references/judging.md). A second reader opens the evidence of every harmful or contradictory finding and of every change you advise. Run `review.py check` again.
7. **Hand over.** Show the person the answer first, then the findings, then the decisions they have to make. Prepare one text for each repository that should do something. Before a text goes to a public place, run `review.py names` on it and read it once more, also for plurals and nicknames of a private project and for details that point to a private project. If the text describes a security fault, find out first whether it is still open. An open one goes to the owner in private, never into a public issue. File or send nothing without the person's yes.

## Rules

- **Pinned commits only.** Other people and agents work in those folders. Never check out, fetch or edit there. For manual Git reads, set `GIT_ALLOW_PROTOCOL=''` and `GIT_NO_LAZY_FETCH=1` in the command environment. If an object is missing, name the repository and ask for a complete clone.
- **Three answers:** `found`, `absent`, `unclear`. An answer nobody proved is `unclear`.
- **A chosen difference is not a fault.** To advise against a recorded decision, say what is new since then.
- **Harm needs a failure that somebody saw.** Everything else is at most a default for new work.
- **The majority proves nothing** when projects copied from each other.
- **Not every project needs the same words.** Share what crosses a border: files that tools of several projects read, words in messages between them, rules one of them hands to others.
- **Say what you did not look at**, with the number of repositories and questions left out.

## The report

Write for somebody who hasn't followed the work:

1. The answer in one or two sentences.
2. What is the same, what differs on purpose, what does harm.
3. The advice, each with its cost.
4. The decisions for the person, each with your recommendation.
5. The date, the commits, what was only read and what was run, and what is missing.

## Neighbours

Each is optional. Without it, do the short version here and say so.

- **context-system** designs a vocabulary, manifests or controlled statements once you know that one is needed.
- **evaluation-system** measures whether something works better, when reading can't settle it.
- **decision-questions** helps when hundreds of items need the same bounded choice.

## Files

- [references/format.md](references/format.md): before you write or repair a review file.
- [references/judging.md](references/judging.md): before you write a finding.
- [references/reader-brief.md](references/reader-brief.md): before you start another reader.
- `packs/naming-and-language.json` and `packs/agent-chat.json`: ready questions.
- `scripts/review.py`: `pin`, `check`, `table` and `names`. Python 3.9 or later and Git, no packages.
- `evals/trigger-activation.suite.yaml`: this skill's trigger cases. Run them again when the description changes.

---
name: cross-repo-review
description: >-
  Compare two or more repositories on one topic with the same questions, checked evidence and past decisions, then
  say what to keep, share or change. Use for "are our projects consistent", "what should these repos borrow from
  each other", shared standards across projects. NOT for naming or structure inside one repo (context-system),
  one diagram of a system (system-atlas), a code review, or making the changes.
---

# Cross-repo review

Ask every repository the same questions, prove each answer, and judge the differences only after you know which were chosen on purpose. Prepare advice and a draft for each repository that needs action. Leave each repository untouched.

## Start small

Start with two or three repositories and up to 15 questions. Expand only after these work. One reader suffices for a small review. For larger reviews use one per repository if available.

## Steps

`review.py` stands for `python3 scripts/review.py` in this skill's folder. From there, give the paths to the review folder (`REVIEW`) and public text (`DRAFT`).

1. **Frame.** Create a private review folder outside the repositories or ignored by Git inside one. Write only there. Copy `templates/review.json` there as `review.json`. Fill in the decision, paths and visibility per [format](references/format.md). Remove `ref` for local HEAD. Ask only for missing facts. Run `review.py pin REVIEW`.
2. **Choose the questions.** Copy a pack from `packs/` to `questions.json` in the review folder and adapt it to the decision. Ask how things work. For new topics use the same format. For names and changed rules, ask what each term means and what the rule requires now.
3. **Read decisions and plans first.** In each repository look through decision records, open and closed issues, and the history for this topic. Note unavailable sources.
4. **Capture.** Use the [reader brief](references/reader-brief.md) even alone. Answer each question for each repository per [format](references/format.md). For naming, quote each definition. Record conflicting rules and decisions separately. Cite file and line for each.
5. **Check.** Run `review.py check REVIEW`. It checks local quotes and searches at the pins and rejects a search with no control hit. Verify web quotes yourself. Then run `review.py table REVIEW`.
6. **Judge.** Read the table row by row and write `findings.json` by the rules in [references/judging.md](references/judging.md). Have a second reader verify harm, contradictions and proposed changes (alone, follow the guide's reread rule). Run `review.py check REVIEW` again.
7. **Hand over.** Use the report below. Before sharing a public draft, run `review.py names REVIEW DRAFT` and reread for plurals and nicknames of private projects and other identifying details. Check whether security faults are still open. Send open ones only to the owner in private. File or send nothing without the person's yes.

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

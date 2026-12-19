# Pickup prompt

Paste as the first message on the target. Fill every bracket or delete its line; keep each step checkable. It holds moment-in-time state, so it is saved beside the source project's files, never committed.

```
Pick up [project] here. You start with only the repository; nothing from the earlier [claude.ai project / session / account] is loaded.

Read first, in order:
1. [AGENTS.md or CLAUDE.md] and the entry files it routes you to.
2. [INSTRUCTIONS.md]: how the work runs (threads, lanes, reviews, who merges). Mirrored from [source] on [date].
3. [The Facts list: path].

Start check:
- [Clone / pull] and run [setup script]. Report what fails and what it needs.
- Run [tests]. Report the counts.
- Tell me which entry files and skills you loaded.

Where the work stands (repository at [commit or "main as of date"]):
- Merged since [point]: [one line each, with PR link].
- Open PRs: [link] [what it waits on] [who drives it next].
- Open threads or tasks: [goal] [state] [next step].

Open decisions (do not decide these; ask me):
- [question] [where it was asked, by link] [the recommended option, if any].

Not available here, and what I will do about it:
- [connector / plugin / secret by name / scheduled task]: [the person's step, or "not needed here"].

First task: [the task, with its acceptance check]
or pick one of: [option A], [option B], [option C].

Rules that the host enforced and that you must keep by hand here: [e.g. "never push to main", "the reviewer is a separate session"].
```

After the prompt, for the transfer proof (skill step 7), the person may paste:

```
Before you start, answer from the repository alone, and say which file told you:
1. What is this project for, and which principles bind every change?
2. How does work run here: lanes, reviews, who merges?
3. What is in flight, and what should you do first?
4. What may you not do without me?
5. Which checks run before a push, and do they pass here?
```

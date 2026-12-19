# Pickup prompt

Paste as the first message on the target. Fill every bracket or delete its line; keep each step checkable. It holds moment-in-time state, so save it only in an authorized location outside the repository. Omit private details and credentials.

Inside the parenthesized checkout chain, each placeholder is a shell word: fill it with the value in single quotes so Bash passes it to Git as data, not text to expand. A branch named `feature/price$USD` goes in as `git fetch origin 'feature/price$USD'`; unquoted, Bash expands `$USD` and Git fetches `feature/price` or fails. Write a single quote inside a value as `'\''`. Outside the chain, write the remote, branch and SHA as plain text.

```
Pick up [project] here. Use the repository and this prompt. Confirm any host access you need.

Read first, in order:
1. [AGENTS.md or CLAUDE.md] and the entry files it routes you to.
2. [INSTRUCTIONS.md]: how the work runs (threads, lanes, reviews, who merges). Mirrored from [source] on [date].
3. [The Facts list: path].

Start check:
- Start from [clean checkout and commit]. Verify the branch commits below before running [trusted setup script]. Report missing access or prerequisites.
- Run [tests]. Report the counts.
- Tell me which entry files and skills you loaded.

Where the work stands (repository at [commit or "main as of date"]):
- Merged since [point]: [one line each, with PR link].
- Unmerged work, including branches without PRs: [credential-free remote] [branch] [commit SHA] (git clone --quiet --no-checkout -- [credential-free remote] target && cd target && git fetch origin [branch] && test "$(git rev-parse FETCH_HEAD)" = [commit SHA] && git checkout --detach FETCH_HEAD). Run it as one chain in a clean copy; if the fetched commit is not [commit SHA], stop and report, and check out nothing else.
- Source-only work: [what remains unavailable and who can provide it].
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
Before starting the task, cite repository files for standing rules, this prompt for current work and observed target results for checks. Flag anything unverified.
1. What is this project for, and which principles bind every change?
2. How does work run here: lanes, reviews, who merges?
3. What is in flight, and what should you do first?
4. What may you not do without me?
5. Which checks run before a push, and do they pass here?
```

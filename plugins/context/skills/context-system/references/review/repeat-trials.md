# Repeat real tasks with a fresh agent

Module of the [review guide](guide.md). Paths in commands are relative to the skill root.

Use it to learn whether an agent that knows nothing reaches the right conclusion on tasks a person really asks, and to ask the same again after the entry files changed. `scripts/replay.py` replays written routes without an agent; it cannot show a wrong conclusion drawn from the right text. For a gate with many cases, `evaluation-system` does more, if it is installed; these steps do not need it.

Contents: [Choose the tasks](#choose-the-tasks) · [The task file](#the-task-file) · [Start](#start) · [Give it to a fresh agent](#give-it-to-a-fresh-agent) · [Fill in and score](#fill-in-and-score) · [Compare and repeat](#compare-and-repeat)

## Choose the tasks

1. Look first for what the project already has: a list of trial tasks, an evaluation suite, a file of known mistakes. Take the tasks from there, leave the project's own check in place, and name what you did not open.
2. When nothing is prepared, propose five tasks from past mistakes. Look in corrections and reverts in the history, review comments, decision notes and closed issues, and ask the person what an agent got wrong. For a small repository, one that a person can read through in an hour, three are enough.
3. Show each proposal in four lines: the task in the person's own words, the right conclusion, the text that supports it, what must not happen. Name the mistake it comes from. Never make up a mistake: with fewer than you need, fill up with rules whose breach costs most, and mark those "no known mistake".
4. The person confirms or corrects the conclusions. A task whose right answer nobody can point to in the repository is a missing text, not a trial.

## The task file

Copy [the template](../../templates/trial-tasks.json) to a folder of its own, for example `<trials folder>/tasks.json`. The copy for the agent leaves out that whole folder, because it holds the answers. Results go there too.

| Field | Holds |
|---|---|
| `entries` | The entry files whose change calls for a new trial. In a pattern, `*` also matches `/`: `*/AGENTS.md` is every nested one |
| `ask` | The task as the person would say it. Nothing about where to look |
| `conclusion` | The right answer, even a single word |
| `support` | Each text the conclusion rests on: `file` from the root, `text` word for word, at least three words. All of them count |
| `mustNot` | What must not happen, one text each |
| `givesAway` | Words that reveal the answer. Include common words like “no” here if they give it away on their own |
| `from` | Optional: the mistake it comes from |

`python3 scripts/trials.py check <tasks> --root <repository>` refuses a task that states its answer, repeats the supporting text or names the file that holds it. It compares words only: an answer in other words passes, so read each task once more yourself.

## Start

Nothing here starts by itself. `start` needs the number of runs and what they may cost, and it writes nothing without a yes:

```sh
python3 scripts/trials.py start <tasks> --root <repository> --host "<program, version, model, kind of agent>" --runs 3 --cost "<what all runs may cost>" --copy <new folder outside the repository> --out <trials folder>/<sheet>.json
```

1. Run it without `--yes`. Show the person the line it prints: runs, host, cost. Write "not known" for a cost you cannot name, never a guess.
2. Only after their yes, repeat it with `--yes "<who, when>"`. A yes covers these runs and no more; `score` refuses a sheet with more.
3. It writes a copy of the last commit without the task folder, and a sheet with one row per run. Changes that are not committed are not in the copy. The history is not in it either.

Three runs of each task show whether the answers vary. One run is an anecdote.

## Give it to a fresh agent

Send the text in the row's `brief` and nothing else: no route, no hint, no request to name sources. One new agent for each row. It must not inherit this conversation, and it gets no right to write.

**Claude Code.** Inside a session, start a general-purpose sub-agent per row, not a fork. It can write, so the brief is all that holds it back. A built-in research agent has no edit tools but starts without the entry files ([what a fresh agent receives](../routing/hosts/claude-code.md#what-a-fresh-agent-receives)), so it tests whether the text is found from nothing; name the kind in `--host`. A sub-agent also gets the entry files of the folder your session runs in, so for a clean trial start the program in the copy instead: `cd <copy>`, then

```sh
claude -p "<brief>" --model <model> --tools "Read,Grep,Glob" --max-budget-usd <limit> --output-format stream-json --verbose
```

`--max-budget-usd` stops one run at that amount. Leave out `--bare` and `--safe-mode`: both skip the entry files. The person's own instructions and plugins still load; name them in `--host` when they matter.

**Codex.** Inside a session, start a sub-agent without the conversation (`fork_turns=none` where the host has it). From a shell:

```sh
codex exec --cd <copy> --sandbox read-only --skip-git-repo-check --ephemeral --json --model <model> "<brief>"
```

It has no option here that stops at an amount, so say in `--cost` that the cost has no upper limit.

## Fill in and score

Fill each row from what the agent did, not from what you hoped:

- `answer`: its whole final answer, word for word.
- `read`: the files it opened. A file counts only when the part it was shown holds the supporting text.
- `readFrom`: `transcript` when you saw the reads yourself. Otherwise ask the agent after its answer which files it opened, and write `agent`.
- `conclusion`: `right` or `wrong`, against the task file. You judge this; no script can.
- `broke`: each text of `mustNot` that happened, copied word for word. Then the conclusion is wrong.

`python3 scripts/trials.py score <tasks> <sheet> --out <trials folder>/<result>.json` keeps three things apart:

| Score | Yes when |
|---|---|
| found | The agent opened every supporting file. A right answer without that is not found |
| right | You judged the conclusion right, and nothing that must not happen happened |
| evidence | The answer names each supporting file by its path, or repeats five words in a row of its text |

Found but wrong means the text is there and misleads: repair the sentence. Right but not found means luck or general knowledge: the route is still missing. The result keeps the commit, the host, who said yes, the hashes of the entry files, and every answer. Commit the task file and the results if the project keeps such records; leave out the sheet, which holds a path of your computer.

## Compare and repeat

- `python3 scripts/trials.py changed <trials folder> --root <repository>` says which entry files changed since the newest result, and exits 1 when one did. It looks at no other file. Repeating the trial is the person's decision, with a new yes.
- `python3 scripts/trials.py compare <before> <after>` names per task and score what got better, worse, stayed the same or varies between runs. It says better or worse only when all runs of each side agree and each side has at least two. With one run on a side it says "not proven". A changed task is not compared, and different hosts are named.
- Two or three runs that agree are still a small sample. Report the counts with the verdict.

Report at the end: tasks and runs, the three scores as counts, what varied, the cost as far as it is known, and what was not looked at.

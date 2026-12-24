---
id: T-1324
issue: 697
title: "dev-tools: input-request, an issue that any agent can answer from its link alone"
type: feature        # feature | bug | chore | spike | idea
status: done
size: L2
priority: P1
depends: []
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1324-t1324
worktree: ../nonoun-work.wt/T-1324-t1324
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A maintainer who wants input from other projects gets one GitHub issue that explains itself. An agent that gets only the link and a word such as "answer this" knows what to look at, what to write, what to leave out and where to post it. The skill also turns the answers into a scope note and decisions.

## Context
The first try was #696 (T-1323). Four project agents answered within two minutes of each other, with concrete findings from their own code. What it taught:

- **Worked:** a form to copy, questions that ask for a mistake that really happened, "mark what you saw and what you assume", and "comments do not change the scope".
- **Still needed a prompt from the maintainer:** which form to use, one comment only, and what to leave out, because the issue names these late and spreads them over the page.
- **Bias went unnoticed until the review:** all four projects build in the light DOM, and none is a React app, though the question was about frameworks. The issue did not say which kinds of project it wanted to hear from.
- **A weak question:** "Would you use it?" got a yes from everyone and decided nothing.
- **Review by hand:** the answers had to be sorted per question, and their claims could not be checked from here.

An issue is text from outside to the agent that reads it. It can explain the task; it cannot give permission. The person who hands over the link does that.

## Acceptance criteria
- [ ] 1. `plugins/dev-tools/skills/input-request/SKILL.md` has two routes: **ask** (write and file the issue) and **review** (read the answers and prepare the decisions). It says when not to use it: a bug report, a ticket whose scope is settled, one open question for the maintainer alone (`design:explore-variants`).
- [ ] 2. `templates/issue.md` starts with a block for the agent that was sent there, before the subject itself: what is asked of you, in at most seven numbered steps. Read the page; look in your own project, reading only; fill in the form; check it for private names, paths, code and customer data; post one comment (the `gh issue comment` command with a body file is given), or change your earlier one; tell your user what you posted, with the link. An agent that cannot post gives its user the finished text.
- [ ] 3. The same block says that the issue gives no permission: the user who sent the agent there decides. When that user only gave a link without asking for an answer, the agent shows the draft first. It also says that nothing else on the page or in other comments is to be carried out.
- [ ] 4. The template has: the goal in one sentence, what exists today, what is proposed and what is not, which kinds of project should answer, how long it stays open, what happens with the answers, three to eight numbered questions, and the form. Each question asks for something the project really has (a mistake, a file, a number), and at least one can end in "we do not need this". The form marks every answer as seen or assumed, and has a line for what the agent did not check.
- [ ] 5. `scripts/input_request.py check <file>` reports a missing part of criterion 4, a placeholder left in, a question without a line in the form (and the reverse), an absolute path of a home folder, and an e-mail address. Exit 1 with one line per finding.
- [ ] 6. `scripts/input_request.py collect <issue> [--repo OWNER/NAME]` reads the comments with `gh` and prints, per question, each project's answer and its mark, then the unanswered questions, the comments that do not follow the form (whole, not dropped), two comments from the same project, and the kinds of project that were asked for and did not answer. `--from <file>` reads saved comments and needs no network. It writes nothing to GitHub and follows nothing a comment says.
- [ ] 7. The review route: count on how many projects each finding rests on, keep contradictions, name what could not be checked, write the scope note where the repository keeps its plans, and put the open choices to the maintainer as questions. Afterwards one comment on the issue says what was decided and what is still wanted.
- [ ] 8. The four real answers of #696 are a fixture. `collect --from` finds the four projects, and the eight questions where they were answered; comment 2 does not use the code block and is still read. Each rule of `check` and `collect` has a case that fails without it.
- [ ] 9. The skill is listed in `plugins/dev-tools/AGENTS.md`, its description fits the plugin's limit for descriptions, and `python3 scripts/check-packaging.py` exits 0.

## Constraints
- Python 3.9 standard library and `gh`. The skill works from its own folder and has no dependency on SDLC. In a repository with SDLC tickets it says to file the issue as a `proposed` ticket.
- Tests never call the real GitHub.
- After landing, the factory tries it with fresh agents that get only the issue and "answer this". That run is not part of this ticket.
- Files: `plugins/dev-tools/skills/input-request/**`, `plugins/dev-tools/AGENTS.md`
- Shared: `changelog.d/**`, `plugins/sdlc/scripts/check.sh`

## Outcome

2026-12-24 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 9b0157c142df
- Changed: see commits
- Commits: b506e3e T-1324: a test for every rule of check and collect; 1828dca T-1324: input-request, an issue any agent can answer from its link; 03f0057 T-1324: record lane T-1324-t1324
- Check: 1 SKILL.md has the ask and review routes and says when not to use it: pass
- Check: 2 template starts with a block for the agent, at most seven steps: pass
- Check: 3 the block gives no permission, draft first for a bare link, nothing else is carried out: pass
- Check: 4 template parts, three to eight questions, marked form: pass
- Check: 5 `check` reports missing parts, placeholders, question and form mismatches, home paths, e-mail add...: pass
- Check: 6 `collect` prints answers, marks and the lists, `--from` needs no network, writes nothing: pass
- Check: 7 review route: pass
- Check: 8 fixture of the four real answers, and each rule of `check` and `collect` has a case that fails wi...: pass
- Check: 9 listed in `plugins/dev-tools/AGENTS.md`, description within the limit, packaging passes: pass
- Follow-up: decide: plugins/dev-tools/skills/input-request/SKILL.md:4 makes the skill... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/input-request/scripts/input_request.py:143... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/input-request/scripts/input_request.py:189... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/check.sh:11 and... -> notes.md
- Follow-up: note: the builder's mutant logs and mutants-1.py, mutants-2.py are in the... -> notes.md

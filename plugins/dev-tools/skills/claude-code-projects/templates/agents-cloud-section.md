<!-- Paste into the repo's canonical entry file (AGENTS.md or CLAUDE.md) and fill in the brackets. Delete lines that do not apply.
     Keep existing decisions and dates. Replace sample grants with the actual limits or refusals. Use UNDECIDED only for unanswered questions. -->

## Claude Code cloud sessions

The user works on this project in Claude Code cloud sessions (decision of [YYYY-MM-DD][; this includes [companion repo/private data]]). A `SessionStart` hook runs `scripts/cloud-setup.sh` in remote sessions; it installs tools and dependencies[ and clones [OWNER/REPO] into `[dir]/`].

- At session start, confirm [`[dir]/.git`, `.venv/bin/python`, `[tool]`] exist. If any is missing, run `bash scripts/cloud-setup.sh` and report what still fails. Repository hooks do not run in multi-repository sessions or project threads, and other harnesses (Codex, Pi) never run Claude Code hooks, so check every time. If the companion repository could not be cloned, tell the user to add it to the cloud environment; do not continue work that needs it.
- Local-only inputs, absent in the cloud: [list]. Stop work that needs them. Never request an excluded input.
- Commit [companion] work with `git -C [dir] …` and push it to its own remote before ending; the VM is discarded. The user has authorized these pushes for cloud work ([YYYY-MM-DD]). <!-- UNDECIDED: "Pushing is not yet authorized: commit, then ask the user before pushing." -->
- For this repository, push a `claude/...` branch [and open a PR when asked]. Never push to the default branch, never merge, never use `--no-verify`. This is the user's standing permission, given [YYYY-MM-DD]. <!-- UNDECIDED: same wording as above. -->
- Run [generators and checks] before committing. A check whose tool is missing reports NOT RUN, never pass.
- Use [`.venv/bin/python`] for scripts and tests.
- In a local session, run `git pull`[ and `git -C [dir] pull --ff-only`] before editing, so cloud work is not overwritten or forked.

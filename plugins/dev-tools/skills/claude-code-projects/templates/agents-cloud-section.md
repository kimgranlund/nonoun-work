<!-- Paste into the repo's canonical entry file (AGENTS.md or CLAUDE.md) and fill in the brackets. Delete lines that do not apply.
     Keep recorded decisions, dates and limits. Use UNDECIDED only for unanswered questions. Never grant permission the user did not give. -->

## Claude Code cloud sessions

Cloud use [decision and date, or UNDECIDED]. Private data [scope and date, or UNDECIDED]. Until approved, keep private inputs local.

- At start run [dependency probe, e.g. `node -e 'require("unit")'` for a CommonJS package named unit]. If it fails, run `bash scripts/cloud-setup.sh` and repeat the probe. Stop dependent work on either failure. Check even if SessionStart ran. Project threads, multi-repository sessions and other harnesses skip this hook.
- Local-only inputs [names and affected tasks]. Leave those tasks local. Report NOT RUN. Use an approved substitute or ask if undecided. Never request an excluded input. Network secret [host and dependent task only]. Confirm with [approved harmless check] or report NOT RUN.
- Companion [repo and only working directory]. Stop if missing. Commit there separately. Push permission [denied and date, UNDECIDED (ask first), or approved branch and date].
- This repository: push permission [denied and date, UNDECIDED (ask first), or approved task branch and date]. Never push to the default branch, merge or use `--no-verify`.
- Run [generators and checks] before committing. A check whose tool is missing reports NOT RUN, never pass.
- Use [`.venv/bin/python`] for scripts and tests.
- Before local edits, confirm each checkout is clean and on the intended branch with its matching upstream, then run `git pull --ff-only` there. Stop on divergence.

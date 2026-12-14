# Handoff prompt (paste as the first message of a cloud session)

Fill in the brackets; keep each step checkable.

```
Pick up [project] in this cloud session.

1. Run the [AGENTS.md] cloud-session checks. If anything is missing, run `bash scripts/cloud-setup.sh` and report what still fails.
2. [Probe the capability the task needs, e.g. a browser launch or an MCP tool, and report plainly if it is absent.]
3. Run [tests] and [freshness or build check].
4. [The task, with its acceptance check. For document or visual work: inspect every affected output; never record a review that did not happen.]
5. Before ending: commit [companion] changes with `git -C [dir] …` and push them; push this repository only as a `claude/...` branch [if asked]. Do not merge.

Report technical checks separately from [content/product] readiness, and list anything that still blocks the work in the cloud.
```

Back on the local machine: `git pull`[ and `git -C [dir] pull --ff-only`] before editing.

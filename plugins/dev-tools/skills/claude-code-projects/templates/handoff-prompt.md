# Handoff prompt (paste as the first message of a cloud session)

Fill in the brackets; keep each step checkable.

```
Pick up [project] in this cloud session.

Owned paths: [the files and folders this session may change]. Everything else is read-only.
Stop condition: stop and report when [the task needs a change outside the owned paths, a change to a shared contract, a new dependency, or access that is missing], or when the same check has failed twice.

1. Run the [AGENTS.md] cloud-session checks. If anything is missing, run `bash scripts/cloud-setup.sh` and report what still fails.
2. [Probe the capability the task needs, e.g. a browser launch or an MCP tool, and report plainly if it is absent.]
3. Run [tests] and [freshness or build check].
4. [The task, with its acceptance check. For document or visual work: inspect every affected output; never record a review that did not happen.]
5. Before ending, check the entry for each repository. Push only where authorized, on the permitted branch (`claude/...` here). Report unsent work and the risk of VM loss. Do not merge.

Evidence to return, for each check: the full commit id it ran on, the command, its exit status, the lines of output that decide it, and a link to the full log somewhere that outlives this VM. List what you could not test as untested, never as passed.

Report technical checks separately from [content/product] readiness, and list anything that still blocks the work in the cloud.
```

Back on the local machine: `git pull`[ and `git -C [dir] pull --ff-only`] before editing.

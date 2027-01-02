# Handoff prompt (paste as the first message of a cloud session)

Fill in the brackets, delete unused steps and copy only decisions recorded in the entry, including refusals.

```
Pick up [project] in this cloud session.

Owned paths: [the files and folders this session may change]. Everything else is read-only.
Stop condition: stop and report when [the task needs a change outside the owned paths, a change to a shared contract, a new dependency, or access that is missing], or when the same check has failed twice.

1. Run the [AGENTS.md] cloud-session checks, including the retry there. Stop dependent steps on failure.
2. [Probe the capability the task needs, e.g. a browser launch or an MCP tool, and report plainly if it is absent.]
3. Run [tests] and [freshness or build check].
4. [The task, with its acceptance check. For document or visual work: inspect every affected output; never record a review that did not happen.]
5. Commit reviewed changes separately in each owned repository. Check each entry. Push only to explicitly authorized branches. If undecided, ask first. Report unsent work and the risk of VM loss. Never merge.

Evidence for each check: commit id and any uncommitted changes, command, exit status and decisive lines. Link a durable log only if sharing it is authorized. Omit private data and values. Mark untested steps NOT RUN.

Report technical checks separately from [content/product] readiness, and list anything that still blocks the work in the cloud.
```

Back locally, follow the entry's update instructions on the pushed task branch in each repository.

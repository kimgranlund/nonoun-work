---
name: git-bare-repo-setup
description: "Set up, operate or migrate to a bare clone with sibling worktrees; diagnose tools that break under it (branch -d refusals, lockfile or path assumptions)."
---

# git-bare-repo-setup

## The layout

In a private parent outside any repository, choose an unused name `project`.
Its `.git` file points to `.bare`, the shared repository. Edit files
in sibling checkouts like `project/main` and
`project/topic`. Run each block in Bash from the stated folder. Stop on any error.

## Fresh setup

From the parent, set `url` to the remote URL or absolute local path.
The source must have a commit. A bare clone needs a fetch mapping for
remote-tracking branches.

```sh
mkdir project &&
git clone --bare "${url:?set url first}" project/.bare &&
echo 'gitdir: ./.bare' > project/.git &&
git -C project config remote.origin.fetch '+refs/heads/*:refs/remotes/origin/*' &&
git -C project fetch origin &&
git -C project remote show origin
```

Read "HEAD branch". Stop if unknown. For a branch other than `main`,
substitute its name in branch arguments and refs throughout. Keep the
directory name `main`. From the parent:

```sh
git -C project worktree add main main &&
git -C project/main branch --set-upstream-to=origin/main &&
git -C project worktree list
```

Expect `project/.bare` and `project/main`. Fetch refreshes `origin/main`,
not your local branch. See the install and path notes below before running tools.

## Move an ordinary clone instead

Dry run first. From the parent of your existing clone (here `old`), inspect it:

```sh
git -C old worktree list &&
git -C old branch -vv &&
git -C old stash list &&
git -C old status --short --ignored --untracked-files=all
```

This example assumes one trusted, self-contained checkout with an ordinary
`.git` directory, full index, absolute origin, local `main` and current `topic`.
Substitute the current branch for the last `topic` in the add command.
If already on main, use `main` throughout instead of `topic` and skip the
second add. Stop for linked trees, submodules, external object stores, custom
worktree paths or operations in progress. Account for every ignored file,
including secrets. Pause writers and back up first. Review the plan with the
owner before applying it. The copy retains local refs, configuration, stashes
and hooks. Only the current branch gets the original index and files.

From the same parent, using Bash, GNU tar and GNU cp:

```sh
set -o pipefail
mkdir project &&
cp -a old/.git project/.bare &&
echo 'gitdir: ./.bare' > project/.git &&
git -C project config core.bare true &&
git -C project worktree add --no-checkout topic topic &&
admin=$(git -C project/topic rev-parse --absolute-git-dir) &&
mv project/.bare/index "$admin/index" &&
tar -C old --exclude=./.git -cf - . | tar -C project/topic -xf - &&
git -C project worktree add main main &&
git -C project worktree list &&
git -C project/topic branch -vv &&
git -C project/topic stash list &&
git -C project/topic status --short --ignored --untracked-files=all
```

Compare tips, tracking, stashes and both status columns. From topic expect
`+ main`. With only the main checkout expect `* main`.
From the parent, `diff -r --no-dereference --exclude=.git old project/topic` (GNU diff)
should print nothing. In each checkout, `git rev-parse --git-common-dir`
should point to `project/.bare`. Keep `old` untouched.

**Way back.** Before new work, return to `old` and repeat the dry run.
This works even after a partial copy. If anything changed since copying,
keep both layouts and reconcile the new commits and files first. Returning
does not transfer later edits. Never delete the only copy of any work.

## Daily operations

- Where a worktree goes: follow the repo's own rule first (its `AGENTS.md`, `worktree_root:` or
  `lanes_root:` in its SDLC settings). SDLC puts lanes of a bare clone in `<bare parent>/lanes/`; the
  `<project>.wt/` sibling root is for an ordinary checkout, not this layout. With SDLC installed,
  `lanes.py probe <name>` prints the path and branch and creates nothing.
- From the main sibling, for a new branch based on its HEAD: `git worktree add ../feature -b feature`.
  For existing `feature`, use `git worktree add ../feature feature`. Check `git worktree list`.
- Remove: only after the branch is proven to be in the integration branch as it is now. Name
  that branch first (here `main` on `origin`; if you are not sure which one it is, stop and
  ask, see pitfall 5). Check with `git worktree list` that the path holds the branch you mean,
  then run this chain from an up-to-date `main` sibling. Any status output stops removal, even ignored files.

  ```sh
  git fetch origin +refs/heads/main:refs/remotes/origin/main &&
    git merge-base --is-ancestor feature origin/main &&
    changes=$(git -C ../feature status --porcelain --ignored --untracked-files=all) &&
    test -z "$changes" && git worktree remove ../feature &&
    git branch -d feature
  ```

  The explicit refspec makes the fetch fail when `main` is gone from `origin`; a plain
  `git fetch origin` succeeds and leaves the old `origin/main` to be tested. `merge-base` exits
  1 for unmerged work (also possible after squash or rebase), 128 for a missing ref.
  On failure keep both, inspect `git status --ignored` in feature and ask. If `git worktree remove` or
  `git branch -d` refuses, report the refusal and stop: no `--force`, no `-D`.
- Dev servers: one per worktree, foreground, each on its own port. A "live view of main"
  is the `main` sibling running dev on its reserved port; feature worktrees pick other
  ports. Never share a server across worktrees.
- Install dependencies separately per worktree. Respect the project's package
  manager and lockfile rules. Review scripts that assume a primary checkout.

## Pitfalls

1. **`git branch -d` does not prove integration.** It checks the branch against its configured
   upstream, and against HEAD only when no upstream is set or the upstream ref is gone. It
   never looks at `origin/main` unless that is the upstream. So it is wrong in both directions:
   a pushed `feature` that tracks `origin/feature` is deleted with only a warning although it
   is not merged, and a branch without an upstream that is merged into `origin/main` is refused
   as "not fully merged" on stale main. Check ancestry independently as above.
2. **Ignored files** are invisible to `git status --porcelain`. Account for
   them before removal. Git can remove a worktree containing ignored files.
3. **Required ignored files** such as local lockfiles need a documented source.
   Bootstrap from a protected copy when missing. Keep secrets private.
4. **Paths** vary. Compare `git rev-parse --git-common-dir` from siblings
   instead of matching path substrings. Resolve it once per run.
5. **Default branch.** `origin/HEAD` may be missing. Check `git remote show origin`
   and confirm the intended integration branch before removing anything.
6. Verify host-specific agent worktree placement and cleanup before relying
   on them. Independent scratch clones stay separate.

## Optional project tooling

If the project supplies setup or migration scripts, check their documentation
for layout and backup rules. Inspect a dry run before applying a migration.

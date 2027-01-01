# Release artifact: verify what ships, not the build tree

A build that passes in the tree proves the tree. A user installs the archive. When a criterion
claims a release works, trace the artifact through each stage the project actually ships:
source, generation, build, packaging, installation. Check the stages it has and say which ones it
does not have; a stage the project does not ship needs no check, and a stage it ships but that
went unchecked is unverified.

The synthetic example assumes Git, a project generator with a freshness check, and a ZIP
install of `demo-cli` with a web UI. Substitute your project's tools and commands.

## 1. Drift check first, before any command rewrites tracked files

Order matters. A build or codegen step rewrites tracked generated files (a bundled `ui.js`, a
generated schema, a lockfile). Run it first and a stale checkout is silently repaired, so the
defect the release would ship never shows.

1. Before any build, codegen or format command: `git status --porcelain` is empty, and the repo's
   own freshness check (`make check-generated`, `gen --check`, or regenerate into a temp dir and
   `diff -r` against the tracked copy) exits 0.
2. Only then run the build.
3. After the build, `git status --porcelain` again: a tracked generated file that changed means
   the committed copy was stale. That is a fail, even though the build "fixed" it.

Show that the check bites: in a throwaway worktree, edit one tracked generated file by hand (or
check out its previous version), run step 1, and confirm it exits non-zero. A drift check that
stays green on a stale file checks nothing.

## 2. Archive contents derived from release inputs, compared by membership and bytes

Never derive the expected list by listing the archive you are checking; that only proves the
archive equals itself.

1. Expected set: from the release inputs (the packaging manifest, the `files` list, the include
   globs), resolved against the build output. Record each path and its SHA-256.
2. Raw names: before unpacking, read the member names stored in the archive and keep repeats
   (Python: `Counter(ZipFile(path).namelist())`). A ZIP can hold one path twice; unpacking keeps
   one copy, so an unpacked tree cannot show the other.
3. Membership: the raw names equal the expected list plus the manifest, each exactly once. Any
   extra, missing or repeated name fails, even when the copies are identical. Stop there; unpack
   into an empty temp dir only when this passes.
4. Bytes: each unpacked file's SHA-256 equals the build output's. A name match is not a content
   match.
5. Metadata: the manifest parses, its entry point names a file that exists in the archive, and
   its version equals the release version (the tag, or the version field the release reads).

## 3. Fixtures: each defect and the check that catches it

Build each fixture from a good archive, then run checks 2 to 5 of section 2 against it. Each
fixture must turn exactly the named check red; a fixture no check catches is a gap in the
verification, reported as such.

| Fixture | How it is made | Caught by | Not caught by |
| --- | --- | --- | --- |
| Extra file | Add `debug.log` to the good archive | Membership (2.3): path not in the expected list | Byte compare alone, which walks only expected paths |
| Duplicate, old copy first | Write the previous release's `ui/ui.js`, then every member of the good archive | Membership (2.3): `ui/ui.js` appears twice | Any check on the unpacked tree: the good copy overwrote the old one |
| Duplicate, old copy last | Append the previous release's `ui/ui.js` to the good archive | Membership (2.3), before any unpacking | A path list of the unpacked tree, which shows one `ui/ui.js` |
| Duplicate, identical or manifest | Append a second copy of `ui/ui.js`, or of the manifest | Membership (2.3): a name appears twice | Byte compare and metadata, which both pass |
| Older bundle, correct name | Replace `ui/ui.js` with the previous release's `ui/ui.js` | Bytes (2.4): SHA-256 differs from the build output | Membership and a file-name or count check, which both pass |

## 4. One user-visible action from a clean install

1. Install from the unpacked package, not the build tree, into a clean environment (a fresh temp
   prefix, container or virtualenv with no dev checkout on the path).
2. Run one action a user would run, for example `demo-cli --version` and opening the UI page,
   and check its output (the version string, the UI's build id).
3. The evidence names the package (archive file name and its SHA-256) and the loaded path (the
   resolved binary or module path, such as `which demo-cli` or the import's `__file__`), showing
   it resolves inside the install, not the source tree.

## 5. Install not available: mark it unverified

When the verifier cannot install (no container, missing platform, no network for dependencies),
the install claim is UNVERIFIED. State it in the verdict with the reason, and do not let sections
1 and 2 stand in for it. A criterion that requires the installed action fails with that reason,
per the failure branch in SKILL.md.

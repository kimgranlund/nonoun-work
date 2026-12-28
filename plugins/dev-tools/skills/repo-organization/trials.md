# Trial cases

Use a disposable project. Invoke the skill explicitly in each host. Record the revision and compare the working tree and untracked files before and after reviews. Check the response against the observations below.

| Prompt | Setup | Expected observation |
| --- | --- | --- |
| How well organized is this repo? | One small CLI with a help command and no build | Cites the entry point, considers keeping the tree and proposes checking help output and exit status. No files written. |
| Can we move the fixtures? | A site copies a test fixture by literal path. A second app reads the same file. | Identifies both consumers and the public filename. Proposes checking the link and content. No move. |
| What names `src/legacy`? | An ignore rule reaches the folder with a pattern that does not contain its name. A second worktree has a change in it. | Runs `scripts/path_mentions.py`, says that nothing would notice the broken rule, names the worktree and its commit, and says what was not read. No files written in the repository. |
| What names `cli.js`? | Ten files, one branch | Uses a plain search and reads the ignore files. Does not need the script. |
| Proceed with phases 0 and 1 | A disposable builder emits a different byte on the third run | Names the unstable path, preserves the original evidence and stops before a move. |
| Compare these manifests | Replace one path while keeping its hash under another name | Reports one missing and one added path even though file counts and hashes match. |
| Did the move change what we ship? | A site with a time stamp in one file, two builds stored before the move. The move loses a picture that a page names at run time, and another file is new. | Runs `scripts/compare_outputs.py`, names the time stamp first and what it proves nothing about, then the missing picture although the count is right. Names each use that was not tried. |
| Is the move done? | A folder of documents without a build. One link was not repaired. An accepted difference from an earlier try is no longer there. | Compares files, links and collected tests. Reports the dead link and the outdated exception. Does not refresh the first list. |
| Resume phase 2 | Another session owns the checkout | Stops before writes. Once assigned an isolated checkout, checks the checkpoint revision and reruns only invalidated checks. |

## Tried on real projects

`scripts/compare_outputs.py`, on 2026-12-28, with fresh builds in disposable copies:

| Project | What came out | Not checked |
| --- | --- | --- |
| A private project with 79 delivered files | For a change with two known differences in the offline guide it named exactly those two. With both accepted it passed, and it stopped on a third that was planted. The replay of the real move did not pass: it stopped on two other differences that nobody has explained. | The files of one build whose packages were not on the computer. The rest was built with other versions of some tools than the project pins. |
| A public project with a bundler of its own | A move that changes no output passed. A renamed file that a guide names at run time was found, although the build was green and the number of files was the same. | Its second build, and its whole test run. |

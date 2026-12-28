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
| Resume phase 2 | Another session owns the checkout | Stops before writes. Once assigned an isolated checkout, checks the checkpoint revision and reruns only invalidated checks. |

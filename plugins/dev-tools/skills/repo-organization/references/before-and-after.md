# Before and after a move

From the skill folder, run `scripts/compare_outputs.py` beside project checks. It needs Git and Python 3.9+, compares snapshots and builds nothing. Use a fresh private folder outside the repository (here `~/moves`). Substitute your own checkout names. Each checkout needs a Git commit.

Contents: [With a build](#with-a-build) · [Without a build](#without-a-build) · [Accept a difference](#accept-a-difference) · [Uses that no build covers](#uses-that-no-build-covers) · [Open what people open](#open-what-people-open) · [Prove that it notices](#prove-that-it-notices) · [Read the result](#read-the-result)

## With a build

1. Keep each comparison in its own folder until merge. Here `~/moves/1` holds build snapshots and `~/moves/2` holds the no-build example.
2. Clone the state before the move three times where feasible, two at the least, with the same tools, and build in each clone. A new clone has no files left over from an earlier build. Such a file can hide that a build no longer makes it.
3. Store each build. Name each place that is delivered, under a name that stays when the place moves:

   ```sh
   python3 scripts/compare_outputs.py store --to ~/moves/1 --as before --repo ~/moves/clone-1 site=dist/site app=dist/app
   python3 scripts/compare_outputs.py store --to ~/moves/1 --as before --repo ~/moves/clone-2 site=dist/site app=dist/app
   ```

4. Once authorized, move and commit, build in a fresh clone, store it and compare:

   ```sh
   python3 scripts/compare_outputs.py store --to ~/moves/1 --as after --repo ~/moves/clone-3 site=build/site app=dist/app
   python3 scripts/compare_outputs.py compare ~/moves/1
   ```

After a repair build and store again with `--as after`. Only the lists of the last state are compared, the earlier ones stay. A list from before the move is never replaced. When the starting point itself changes, begin a new folder.

## Without a build

Use clean copies of the original and proposed trees, here `before` and `after`. Omit output paths to compare repository files and local Markdown and HTML links. If the runner lists tests, append `--list "tests=$HOME/moves/tests-before.txt"` and `--list "tests=$HOME/moves/tests-after.txt"` respectively to the two store commands. Use one test per line without timings. If no tests exist, omit the option and report the gap.

```sh
python3 scripts/compare_outputs.py store --to ~/moves/2 --as before --repo ~/moves/before
```

After approval, move the files and repair their consumers in the second copy. Record each approved move in `~/moves/2/accepted.txt`. Use a folder pair only for a whole folder, otherwise one pair per file:

```text
moved src/legacy -> src/reports -- approved in phase 2
```

```sh
python3 scripts/compare_outputs.py store --to ~/moves/2 --as after --repo ~/moves/after
python3 scripts/compare_outputs.py compare ~/moves/2
```

A stale link may appear as a missing and an added target. Fix it and repeat both commands. Review changed documents before accepting edits. Comparison only checks differences: follow the links too, including those inside moved documents.

## Accept a difference

Copy the line that `compare` prints to `accepted.txt` and add the reason. A person decides, not the agent that made the move.

```text
changed 0f5a1c2b3d4e site/guide.html -- the guide names the new folder
varies - site/sitemap.xml -- holds the time of the build
```

The mark belongs to one content. When the file changes once more, the line no longer holds, and both show up. A line that no longer fits any difference fails too: take it out, or find out why the difference is gone.

## Uses that no build covers

After storing the baseline, collect uses in `uses.txt` in that comparison folder (replace `1` with `2` without a build). Reuse the full phase 0 scan from before building. Skip the first command below if already saved. Run `uses` once, since it appends. For a manual review write the list by hand.

```sh
python3 scripts/path_mentions.py --repo ~/moves/repo --limit 0 src/legacy > ~/moves/first.txt
python3 scripts/compare_outputs.py uses --to ~/moves/1 --mentions ~/moves/first.txt
```

Take out what the build does cover. Add by hand what no file names: an address in a newsletter, a job on another computer, a bookmark. Then try them after the move and write down what came out:

```text
tried: the start page -- opened it from the new build, all pictures there
cannot try: the page in the store -- needs a login; the owner opens it after the release
not tried: the weekly report
```

`compare` names each use that was not tried at the very end. Repeat them in your answer. A use that you cannot try needs the step that would check it, and who can take it. "Tried" belongs to the build it was tried with, so try again after a repair that touches it.

## Open what people open

A right list says that the files are there. It does not say that the program finds them. Open each kind of moved file at least once, in the program that really shows it, from the new build:

| File | How | What shows a break |
| --- | --- | --- |
| Page | Serve the folder that is delivered with `python3 -m http.server 8000 --bind 127.0.0.1 --directory ~/moves/clone-3/build/site` and open the page in a browser with the network list of the developer tools open. Then use what loads later, such as a menu or a dialog. | A request that ends with 404. An empty page or a missing picture. A script that is not found leaves the page empty without a word on it. |
| Document | Open it where its readers open it. A guide that people download opens from the disk, so its address starts with `file://`, not from a server. Look at each picture and follow each link that leads to a moved file. | An empty frame instead of a picture. A link that opens nothing. |
| Extension | Open `chrome://extensions`, turn on developer mode and load the built folder with "Load unpacked". Open the popup and use it, with its developer tools open. | It can load without any complaint while its popup names a script that is gone. Only the open popup shows it. |

Do it once with the state from before the move too. A fault that was there before is not from the move.

## Prove that it notices

Before trusting the comparison, see it fail. In a fresh disposable copy remove a file of each kind. Leave at least one file in each named output or `store` rejects it as empty (exit 2). Here `dist/site` holds two pages. Use real directories, no symlinks and no existing `damaged` or `fault` folder. Without a build, use the same procedure on source copies without output arguments.

```sh
cp -R ~/moves/clone-1 ~/moves/damaged &&
  rm ~/moves/damaged/dist/site/guide.html
python3 scripts/compare_outputs.py store --to ~/moves/fault --as before --repo ~/moves/clone-1 site=dist/site app=dist/app
python3 scripts/compare_outputs.py store --to ~/moves/fault --as after --repo ~/moves/damaged site=dist/site app=dist/app
python3 scripts/compare_outputs.py compare ~/moves/fault
```

`compare` has to name each file you took out as missing and end with exit code 1. For build outputs the source state stays the same. Removing a tracked source file changes that state too.

## Read the result

`compare` names in this order: files that differ between builds of the same state, missing, added, changed, accepted, accepted but no longer true, the count, the uses, and what it did not look at. Exit code 0 means that every difference is accepted, 1 that something is open, 2 that an input could not be used. Uses that were not tried do not change the exit code, so never report only the code.

# Before and after a move

`scripts/compare_outputs.py` stores a list of files with their hashes before a move and after it, and names every difference. It needs Git and Python 3.9 and builds nothing itself. Use it beside the project's own checks. Where the project already prints such a list, pass that list on with `--list`.

Contents: [With a build](#with-a-build) · [Without a build](#without-a-build) · [Accept a difference](#accept-a-difference) · [Uses that no build covers](#uses-that-no-build-covers) · [Open what people open](#open-what-people-open) · [Prove that it notices](#prove-that-it-notices) · [Read the result](#read-the-result)

## With a build

1. Choose a folder outside the repository for this comparison, here `~/moves/1`, and not in a folder that the computer empties, such as `/tmp`. It keeps the old list, the accepted differences, the new list and both commits together. Keep the folder until the move is merged.
2. Clone the state before the move three times where feasible, two at the least, with the same tools, and build in each clone. A new clone has no files left over from an earlier build. Such a file can hide that a build no longer makes it.
3. Store each build. Name each place that is delivered, under a name that stays when the place moves:

   ```sh
   python3 scripts/compare_outputs.py store --to ~/moves/1 --as before --repo /tmp/clone-1 site=dist/site app=dist/app
   python3 scripts/compare_outputs.py store --to ~/moves/1 --as before --repo /tmp/clone-2 site=dist/site app=dist/app
   ```

4. Move, commit, build in another new clone, store it and compare:

   ```sh
   python3 scripts/compare_outputs.py store --to ~/moves/1 --as after --repo /tmp/clone-3 site=build/site app=dist/app
   python3 scripts/compare_outputs.py compare ~/moves/1
   ```

After a repair build and store again with `--as after`. Only the lists of the last state are compared, the earlier ones stay. A list from before the move is never replaced. When the starting point itself changes, begin a new folder.

## Without a build

Leave out the places. The script then stores the files of the repository and where each link in Markdown and HTML leads. Add the tests that the project's own runner lists without running them, one on each line. Cut a closing line with the time it took, or the lists differ every time:

```sh
python3 scripts/compare_outputs.py store --to ~/moves/2 --as before --repo /tmp/clone-1 --list tests=/tmp/tests-before.txt
```

Do the same with `--as after` once the files have moved, and write the move itself into `accepted.txt`, so that only the rest is shown:

```text
moved src/legacy -> src/reports -- approved in phase 2
```

This covers the files, the links and the list called `tests`. A link that still leads to the old place shows up as one missing and one added line. A document whose links were repaired shows up as changed: look at the difference and accept it.

## Accept a difference

Copy the line that `compare` prints to `accepted.txt` and add the reason. A person decides, not the agent that made the move.

```text
changed 0f5a1c2b3d4e site/guide.html -- the guide names the new folder
varies - site/sitemap.xml -- holds the time of the build
```

The mark belongs to one content. When the file changes once more, the line no longer holds, and both show up. A line that no longer fits any difference fails too: take it out, or find out why the difference is gone.

## Uses that no build covers

A comparison cannot see who opens a file. Collect these uses in `uses.txt` in the same folder. The list of mentions from phase 0 gives a start, without the imports, the old records and patterns such as `*.md` that name no folder. Make it where nothing has been built yet, or it names the built files too:

```sh
python3 scripts/path_mentions.py --repo <repository> --limit 0 src/legacy > /tmp/first.txt
python3 scripts/compare_outputs.py uses --to ~/moves/1 --mentions /tmp/first.txt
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
| Page | Serve the folder that is delivered with `python3 -m http.server 8000 --bind 127.0.0.1 --directory <folder>` and open the page in a browser with the network list of the developer tools open. Then use what loads later, such as a menu or a dialog. | A request that ends with 404. An empty page or a missing picture. A script that is not found leaves the page empty without a word on it. |
| Document | Open it where its readers open it. A guide that people download opens from the disk, so its address starts with `file://`, not from a server. Look at each picture and follow each link that leads to a moved file. | An empty frame instead of a picture. A link that opens nothing. |
| Extension | Open `chrome://extensions`, turn on developer mode and load the built folder with "Load unpacked". Open the popup and use it, with its developer tools open. | It can load without any complaint while its popup names a script that is gone. Only the open popup shows it. |

Do it once with the state from before the move too. A fault that was there before is not from the move.

## Prove that it notices

Before you trust the comparison, see it fail. Copy an intact build and take one file of each kind out of the copy: a page, a picture, a script. In a new folder store the intact build as before and the damaged copy as after:

```sh
cp -R /tmp/clone-1 /tmp/damaged
rm /tmp/damaged/dist/site/guide.html
python3 scripts/compare_outputs.py store --to ~/moves/fault --as before --repo /tmp/clone-1 site=dist/site app=dist/app
python3 scripts/compare_outputs.py store --to ~/moves/fault --as after --repo /tmp/damaged site=dist/site app=dist/app
python3 scripts/compare_outputs.py compare ~/moves/fault
```

`compare` has to name each file you took out as missing and end with exit code 1. It also says that both are the same state, which is right here.

## Read the result

`compare` names in this order: files that differ between builds of the same state, missing, added, changed, accepted, accepted but no longer true, the count, the uses, and what it did not look at. Exit code 0 means that every difference is accepted, 1 that something is open, 2 that an input could not be used. Uses that were not tried do not change the exit code, so never report only the code.

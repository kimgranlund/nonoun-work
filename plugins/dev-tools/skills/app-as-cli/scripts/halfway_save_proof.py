#!/usr/bin/env python3
"""Halfway save proof: stop a save at step 1, 2, 3 and so on, and read everything again after each stop.

Usage: halfway_save_proof.py               the sound save passes and each faulty save is caught; exit 0
       halfway_save_proof.py --list-first  the test on the save that writes its list first; exits 1

To test your own app, copy the first part (Stopped, Disk and stop_at_each_step), or write it again in your
language: it is short. Then give it four things:
  save(disk, state)  your save, with each write, rename and remove going through `disk`
  read(folder)       your load, as after a restart: it returns the whole state and raises when it cannot
  old, new           two states that differ: change one item, keep one, remove one and add one
Every file is in a temporary folder. Standard library only.
"""
# Part 1: copy this, the imports included.

import argparse, contextlib, hashlib, io, json, sys, tempfile
from pathlib import Path


class Stopped(Exception):
    """The program ended here."""


class Disk:
    """Counts each step that changes the folder. At step `stop_at` the program ends: nothing after it happens."""

    def __init__(self, folder, stop_at=None, half=False):
        self.folder, self.stop_at, self.half = Path(folder), stop_at, half
        self.steps, self.stopped = [], False

    def _step(self, name, write_half=lambda: None):
        if self.stopped:  # an ended program runs no cleanup either
            raise Stopped()
        self.steps.append(name)
        if len(self.steps) == self.stop_at:
            self.stopped = True
            if self.half:
                write_half()
            raise Stopped()

    def write(self, name, text):
        path = self.folder / name
        self._step(f"write {name}", lambda: path.write_text(text[:len(text) // 2], encoding="utf-8"))
        path.write_text(text, encoding="utf-8")

    def rename(self, name, to):
        self._step(f"rename {name} to {to}")
        (self.folder / name).replace(self.folder / to)

    def remove(self, name):
        self._step(f"remove {name}")
        (self.folder / name).unlink()


def stop_at_each_step(save, read, old, new):
    """Returns the steps of a save that is not stopped, and the findings. No finding is a pass."""

    def attempt(stop_at=None, half=False):
        """Save old, save new with a stop, read; then save new again, read. An error stands in for a state."""
        def look(act):
            try:
                return act()
            except Exception as e:
                return f"an error ({type(e).__name__})"

        with tempfile.TemporaryDirectory(prefix="halfway-save-") as folder:
            save(Disk(folder), old)
            before = look(lambda: read(Path(folder)))
            disk = Disk(folder, stop_at, half)
            look(lambda: save(disk, new))
            after = look(lambda: read(Path(folder)))
            again = look(lambda: (save(Disk(folder), new), read(Path(folder)))[1])
        return disk.steps, before, after, again

    if old == new:
        return [], ["old and new are the same state, so the test proves nothing"]
    steps, before, after, _ = attempt()
    if before != old:
        return steps, [f"the old state reads back as {before}"]
    if after != new:
        return steps, [f"without a stop, the new state reads back as {after}"]
    if not steps:
        return steps, ["the save made no step through the disk, so nothing can be stopped"]
    findings = []
    for n, name in enumerate(steps, 1):
        for half in (False, True):
            _, _, after, again = attempt(n, half)
            where = f"stopped {'halfway through' if half else 'before'} step {n} ({name})"
            if after not in (old, new):
                findings.append(f"{where}: reads as {after}, not as the old or the new state")
            if again != new:
                findings.append(f"{where}: the next save leaves {again}, not the new state")
    return steps, findings


# Part 2: the example. A library of saved items: one file per item, and list.json, which names the files.

def listed(folder):
    path = folder / "list.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def read_library(folder):
    return {item: json.loads((folder / file).read_text(encoding="utf-8")) for item, file in listed(folder).items()}


def files_for(items):
    """A changed item gets a new file name, so the file that the old list names is never touched."""
    texts = {item: json.dumps(value) for item, value in items.items()}
    return {item: (f"{item}-{hashlib.sha256(text.encode()).hexdigest()[:12]}.json", text)
            for item, text in texts.items()}


def save_library(disk, items):
    in_use, files = set(listed(disk.folder).values()), files_for(items)
    for file, text in files.values():
        if file not in in_use:  # a file that no list names may be half of one, so it is written again
            disk.write(file, text)
    disk.write("list.tmp", json.dumps({item: file for item, (file, _) in files.items()}))
    disk.rename("list.tmp", "list.json")  # the one step that turns the old state into the new one
    keep = {file for file, _ in files.values()}
    for path in sorted(disk.folder.glob("*-*.json")):
        if path.name not in keep:
            disk.remove(path.name)


# Part 3: the faulty saves, one per rule of the test.

def list_first(disk, items):
    files = files_for(items)
    disk.write("list.tmp", json.dumps({item: file for item, (file, _) in files.items()}))
    disk.rename("list.tmp", "list.json")
    for file, text in files.values():
        disk.write(file, text)


def list_first_with_cleanup(disk, items):
    old = json.dumps(listed(disk.folder))
    try:
        list_first(disk, items)
    except Stopped:
        disk.write("list.json", old)
        raise


def same_names(disk, items):
    for item, value in items.items():
        disk.write("item.tmp", json.dumps(value))
        disk.rename("item.tmp", f"{item}.json")
    disk.write("list.tmp", json.dumps({item: f"{item}.json" for item in items}))
    disk.rename("list.tmp", "list.json")


def trusts_leftovers(disk, items):
    files = files_for(items)
    for file, text in files.values():
        if not (disk.folder / file).exists():
            disk.write(file, text)
    disk.write("list.tmp", json.dumps({item: file for item, (file, _) in files.items()}))
    disk.rename("list.tmp", "list.json")


def one_file_in_place(disk, items):
    disk.write("all.json", json.dumps(items))


def read_one_file(folder):
    return json.loads((folder / "all.json").read_text(encoding="utf-8"))


def past_the_disk(disk, items):
    (disk.folder / "all.json").write_text(json.dumps(items), encoding="utf-8")


def saves_once(disk, items):
    if not (disk.folder / "all.json").exists():
        one_file_in_place(disk, items)


OLD = {"a": {"size": 1}, "b": {"size": 2}, "c": {"size": 3}}
NEW = {"a": {"size": 10}, "b": {"size": 2}, "d": {"size": 4}}


def main(argv):
    parser = argparse.ArgumentParser(description="Stop a save at each step and read everything again.")
    parser.add_argument("--list-first", action="store_true", help="test the save that writes its list first")
    if parser.parse_args(argv).list_first:
        _, findings = stop_at_each_step(list_first, read_library, OLD, NEW)
        print("\n".join(findings))
        return 1 if findings else 0

    failed = []

    def check(name, ok, seen):
        print(f"{'PASS' if ok else 'FAIL'} {name}" + ("" if ok else f": {seen}"))
        if not ok:
            failed.append(name)

    def caught(name, save, read, part, old=OLD, new=NEW):
        _, findings = stop_at_each_step(save, read, old, new)
        check(f"caught: {name}", any(part in f for f in findings), findings)

    steps, findings = stop_at_each_step(save_library, read_library, OLD, NEW)
    check("sound: a changed library reads as old or new after every stop", not findings, findings)
    check("sound: every write, rename and remove is a step",
          [s.split()[0] for s in steps] == ["write", "write", "write", "rename", "remove", "remove"], steps)
    _, findings = stop_at_each_step(save_library, read_library, {}, NEW)
    check("sound: so does the first save of all", not findings, findings)

    caught("the list is written first", list_first, read_library,
           "stopped before step 3 (write a-")
    caught("the list is written first and put back by a cleanup that an ended program never runs",
           list_first_with_cleanup, read_library, "stopped before step 3 (write a-")
    caught("files keep their names, so an old list finds new items", same_names, read_library,
           "reads as {'a': {'size': 10}, 'b': {'size': 2}, 'c': {'size': 3}}")
    caught("the next save trusts half a file", trusts_leftovers, read_library,
           "stopped halfway through step 1 (write a-")
    _, findings = stop_at_each_step(one_file_in_place, read_one_file, OLD, NEW)
    check("caught: one file is written in place, seen only halfway through the write",
          findings == ["stopped halfway through step 1 (write all.json): reads as an error (JSONDecodeError), "
                       "not as the old or the new state"], findings)
    caught("the save goes past the disk", past_the_disk, read_one_file, "no step through the disk")
    caught("the save keeps the old state", saves_once, read_one_file, "without a stop, the new state reads back")
    caught("the load does not return what was saved", save_library, lambda folder: NEW, "the old state reads back")
    caught("the two states are the same", save_library, read_library, "the same state", new=OLD)
    with contextlib.redirect_stdout(io.StringIO()) as shown:
        code = main(["--list-first"])
    check("--list-first prints the findings and exits 1", code == 1 and "stopped before step 3" in shown.getvalue(),
          (code, shown.getvalue()))
    print(f"{len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

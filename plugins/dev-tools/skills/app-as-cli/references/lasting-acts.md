# Acts that last

This extends B2, B3 and D2 in [the skill](../SKILL.md). Undo covers the document. It does not cover a save that stops halfway, the state beside the document, or an act that leaves the app. This page covers those three.

The examples come from two browser editors that each hold one document. Nobody who runs a server, a database or an app with several users at once has added to this page, so it has no rules for them.

## A save of several files

[Write a temp file, then rename it](the-doors.md#state-for-a-stateless-door) keeps one file whole. A library of saved items is often several files and a list that names them, and a save can stop between any two of them. One editor's test left a list that named a file which was never written.

Save in this order:

1. **Write the changed files under new names**, for example with a hash of the content in the name. Never write over a file that the current list names: the old state needs it.
2. **Write the list last**, as a temp file, then rename it over the old list. That rename is the one step that turns the old state into the new one.
3. **Remove the files that the new list does not name.** Not earlier, because the old list still needs them.

A stop before the rename leaves the old state, and a stop after it leaves the new one. The next save starts again from the list. It does not trust a file that the list does not name, because that file may be half written, so it writes the file again. Step 3 then clears what the stopped save left behind.

- *Check:* stop the save at step 1, 2, 3 and so on. After each stop, load everything as after a restart: it is the whole old state or the whole new state. Then save again: it is the new state.
- *Negative controls:* a save that writes the list first fails the test. So does one that renames each file into its old name: every file is whole, but the old list then finds new items.

[`scripts/halfway_save_proof.py`](../scripts/halfway_save_proof.py) is that test with a small example. Run it from the skill's folder:

```
python3 -B scripts/halfway_save_proof.py
python3 -B scripts/halfway_save_proof.py --list-first
```

The first form passes the sound save and catches each faulty one (exit 0). The second shows the findings for the save that writes its list first (exit 1). To test your own app, copy part 1 of the script, or write it again in your language, and give it your save, your load and two states. Every write, rename and remove of the save has to go through its `Disk`.

The test ends the program, not the power. After a power cut, a disk may hold the rename without the bytes, unless the save flushes each file (`fsync`) before the rename.

## State beside the document

An app stores more than its document, and that part tends to grow without commands: one of the two editors had one path for its document and 19 direct writes to browser storage in 8 files. A door then lacks the act, or does it past the permission table.

List every place that the app stores something. Each one gets a command and a row in the permission table (B3), like an edit, or a written reason why not:

| State | Example | Command, or the reason for none |
|---|---|---|
| Settings | theme, export format | `settings.set`; a setting that loosens the permission table belongs to the person alone |
| Saved items | presets, samples, templates | `preset.save`, `preset.remove`; saving over a name that exists is a replace, not an add |
| Device links | a MIDI port, a folder that the person picked | `device.link`, `device.unlink`; where the platform wants a gesture, [`needs_person`](policy-gate.md#acts-that-need-a-persons-gesture-b3-d1) |
| Side files | notes, thumbnails, an index | a command for what a person wrote; for a thumbnail, the reason "built again from the document" |
| View state | window size, scroll position | often none: "only this window reads it" |

Undo rarely covers this state. Say so in each command's declaration, and choose its protection from [the last section](#acts-that-cannot-be-undone-or-repeated).

- *Check:* the Writes check of [the checker](checker.md) finds no write call outside the places you allow, and each allowed place has its reason. For each command here, one test per caller row.
- *Negative control:* a new direct write to storage in any other file turns the check red.

## Acts that cannot be undone or repeated

An export over a file, a removed preset, a sent message, a paid request: no undo brings these back, and a second run may do harm. Give each one at least one of four answers, before its first door:

| Answer | What the app does | Fits |
|---|---|---|
| Ask | Shows what will happen and waits for the person. With nobody there to answer, it refuses | a paid request, a message to other people |
| Refuse | Does not run while something would be lost, and names a way that works | an export to a path that exists |
| Keep a copy | Keeps the old version first, under a name that replaces no earlier copy, and says where it is | removing or replacing a saved item |
| An id per act | The caller makes one id for the act and sends the same id with each retry. The receiver runs an id once and answers a repeat with the first result | a request that timed out |

- **An id protects the second run, not the first.** A paid request needs the id and also a person's yes.
- **The receiver has to honour the id.** When it does not, a request with no answer has an unknown result. Say that, and let the person decide; never retry on your own.
- **Keep the id until the result is known**, stored before the request goes out, so that a restart retries under the same id.
- **A replay never runs these acts.** The script holds them as `# … (not replayed)` (C1).
- **Whether something would be lost** depends on the state now, not on the command's name: [decide by effect](policy-gate.md#decide-by-effect-not-by-name-b3).

In the checker's input, such a command has `undo: false` and a `protection` of `ask`, `refuse` or `copy`. It has no word for an id.

- *Check:* for each act, run it twice where something would be lost. The app asks, refuses, or leaves a copy of each version that it replaced. For an id, send the same act twice with one id: the receiver has it once.
- *Negative control:* a caller that makes a new id for each try reaches the receiver twice, and the test fails.

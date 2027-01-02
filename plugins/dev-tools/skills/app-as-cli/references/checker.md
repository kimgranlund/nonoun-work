# The checker

[`scripts/check_app.py`](../scripts/check_app.py) checks an app against four rules of [the skill](../SKILL.md). It needs Python 3.9 and nothing else, and the app can be in any language. It cannot read an unknown app, so the project writes one input file, `app.json`, and a runner.

Run it from the skill's folder:

```
python3 -B scripts/check_app.py examples/sound/app.json
python3 -B scripts/check_app.py --prove examples/sound/app.json
```

The first form checks the app: exit 0 is a pass, 1 a finding, 2 an input that is refused, with the field named. `--prove` plants faults for each check in a copy of the input and exits 1 when a check stays green. Only a finding that names the planted fault counts as red, so the runner has to refuse a line that is no command. Run it once per app and after each change to the runner, because a check that cannot fail proves nothing.

## The checks

| Check | Part | Fails when |
|---|---|---|
| Reach | D1, D2 | A command is missing from a surface and no reason is written. A reason is written for a command that is there or does not exist. A surface has a command that `commands` lacks |
| Undo | A1, A2 | An example is refused or changes nothing, or one undo does not bring the digest back. A command that undo does not cover names no protection. A read changes the document. No command has `undo: true` |
| Writes | A1 | A named write call stands outside its allowed places (file and line). A named call is found nowhere, or a file pattern matches nothing |
| Words | A5 | Never. It lists each argument name that has another type or another stated meaning in two commands, for a person to read |

A missing `inverse` is no failure: the undo check runs the undo instead. A refused line, an empty digest, a late runner and a wrong number of answers are findings, never a pass.

## Try the command line

Add `--cli` after the input file. The checker **executes the program you name** once with the remaining arguments and one final `--help`, without a shell. Use a program on your path or an absolute path. Quote each argument that contains spaces or shell punctuation. This small example from the skill folder passes with five names:

```sh
python3 -B scripts/check_app.py examples/sound/app.json --cli python3 -c 'import argparse; argparse.ArgumentParser(description="item.add item.rename item.remove item.list list.export").parse_args()'
```

The program starts in an empty temporary folder with no input. A launch failure, more than three seconds, a nonzero exit or any files or folders left there count as findings. Help must appear on standard output within 1 MiB. Empty output and help only on standard error get separate findings. Each registry name must appear in full, with the same case. ANSI color codes are ignored. For example, `item.add.more` cannot stand for `item.add`. Read the wording yourself.

Use a trusted program. The temporary folder is no sandbox. The program inherits your environment and can use the network or write elsewhere. The checker sees only what remains in that folder when the program ends.

Without `--cli`, the command line reports `help: not run`. The Python functions keep their original reports by default. Run `--prove` separately. It checks the four rules above and cannot be combined with `--cli`.

## The input

This sketch assumes a Node.js project with its own runner and sources. It omits the declaration of `item.add` used in setup. For a complete input see [the working example](../examples/sound/app.json). Paths start at the folder of `app.json`. Fields that are not named below, such as `inverse` or `aliases`, are ignored, so a [generated registry file](registry.md#a-generated-registry-file-a2) can be the source of `commands`.

```json
{
  "commands": [
    {
      "name": "item.remove",
      "effect": "edit",
      "undo": true,
      "input": {"properties": {"id": {"type": "string", "description": "the id of the item"}}},
      "setup": ["item.add id=a text=Milk"],
      "example": "item.remove id=a"
    },
    {
      "name": "list.export",
      "effect": "file",
      "undo": false,
      "protection": "refuse",
      "input": {"properties": {"path": {"type": "string", "description": "the file to write"}}},
      "example": "list.export path=list.json"
    }
  ],
  "surfaces": [
    {"name": "shell", "commands": ["item.remove", "list.export"]},
    {"name": "chat", "commands": ["item.remove"], "left_out": {"list.export": "a chat has no folder to write to"}}
  ],
  "runner": {"command": ["node", "tools/run-lines.mjs"], "undo": "undo", "timeout": 30},
  "writes": {
    "calls": ["localStorage.setItem", "writeFile"],
    "files": ["src/**/*.js"],
    "allowed": [{"path": "src/store.js", "reason": "the one place that saves"}]
  }
}
```

| Field | Holds |
|---|---|
| `commands[].effect` | `read`, `view`, `edit`, `file` or `external` (A3) |
| `commands[].undo` | `true` when undo covers the command |
| `commands[].protection` | For a command that undo does not cover and that is no `read` or `view`: `ask` (a person confirms), `refuse` (it refuses to replace or remove) or `copy` (it keeps a copy) |
| `commands[].input` | The JSON Schema of the arguments. Each property needs a `type`; its `description` is the stated meaning |
| `commands[].setup` | Lines needed before the example. Omit this field for no setup (`[]` is refused) |
| `surfaces[].commands` | The commands that the surface has, by their names in `commands`. Let the surface print this list; a copy of `commands` always passes |
| `surfaces[].left_out` | Optional: a reason for each command that is missing |
| `runner.command` | The program and its arguments, started in the folder of `app.json` |
| `runner.undo` | The line that undoes the last command |
| `runner.timeout` | Optional: seconds per session, 1 to 3600, 30 when left out |
| `writes.calls` | Write calls as they stand in the code. They are found as whole words, in comments too |
| `writes.files`, `writes.allowed[].path` | File patterns; `**` stands for any folders. Names that start with a dot are found only when the pattern spells the dot |

## The runner

The checker starts the runner once per command that it runs. Each start is a fresh session with an empty or fixed document. The runner reads one line per command from its input until the input ends, and prints one line of JSON for the start and one after each command:

```
{"ok": true, "digest": "4f53cda18c2b"}
{"ok": true, "digest": "9a1c07e5d210"}
{"ok": false, "error": "no item b"}
```

- The digest is a hash of the document. Leave out what undo should not restore, such as the selection, and nothing else.
- Print nothing else to standard output. Exit 0 when every line ran.
- Use a trusted runner with side effects stubbed, even for `--prove`. The checker selects examples with `undo: true` or effect `read` or `view`. It sends setup, example and undo lines as written, without checking what they do.

## The examples

- [`examples/sound`](../examples/sound/app.json): a to-do list that passes.
- [`examples/faulty`](../examples/faulty/app.json): a board of cards with one fault per check, each named in its report.

`scripts/test_check_app.py` checks both, and each rule of the checker on its own.

## What it does not check

Each report ends with this list for the app at hand. A pass says nothing about permissions, replay or addressing, about writes under an alias, or about anything the digest leaves out. It also takes the lists, reasons and protections in the input as stated.

"""Chair mailbox. The host copies this file alone to the round as panel.py."""

import argparse
import json
import os
from pathlib import Path
import tempfile
import time


def load(name):
    return json.loads(Path(name).read_text(encoding="utf-8"))


def check_slots(slots, seats):
    if not isinstance(slots, list) or any(not isinstance(s, str) or s not in seats for s in slots):
        raise ValueError("expected a list of roster slots")
    if len(slots) != len(set(slots)):
        raise ValueError("duplicate slot")


def dispatch(batch, slots, seats):
    check_slots(slots, seats)
    if not slots:
        raise ValueError("empty dispatch")
    if batch == "retry" and not Path("start.reply").is_file():
        raise ValueError("collect start before retry")
    # Publish only a complete request. A hard link also refuses a racing second dispatch.
    with tempfile.NamedTemporaryFile(mode="w", dir=".", encoding="utf-8") as tmp:
        json.dump(slots, tmp)
        tmp.flush()
        os.link(tmp.name, batch + ".request")
    print("Dispatched", slots)


def collect(batch, seats):
    reply = Path(batch + ".reply")
    for _ in range(100):
        if reply.is_file():
            break
        time.sleep(0.2)
    if not reply.is_file():
        print("pending")
        return
    for slot, result in load(reply).items():
        print(slot, seats[slot], result["status"], len(result["text"]))
    print("Inspect text with python3 panel.py show <slot> ...")


def cell(text):
    return text.replace("|", "&#124;").replace("\n", "<br>")


def one_line(text):
    """Keep free text inside its own paragraph: no line break of any kind and no HTML tag."""
    return "<br>".join(text.replace("<", "&lt;").splitlines())


def render(seats, results, notes) -> str:
    """Build the same roll-up from the Chair's mailbox or the host's original replies."""
    if not isinstance(notes, dict) or set(notes) != {"unresolved", "unmeasured"}:
        raise ValueError("notes must contain only unresolved and unmeasured")
    unresolved = notes["unresolved"]
    if not isinstance(unresolved, str) or not unresolved.strip():
        raise ValueError("unresolved must be a nonempty string")
    missing = notes["unmeasured"]
    check_slots(missing, seats)
    if not seats or not isinstance(results, dict) or results.keys() - seats.keys():
        raise ValueError("expected replies for roster slots only")

    rows = [
        "# Chair roll-up: deliberation round", "",
        "| Critic | Response to finding(s) | Severity changes and causes | Joint finding proposed? |",
        "|---|---|---|---|",
    ]
    full = []
    for slot, handle in seats.items():
        if slot in missing:
            rows.append(f"| {handle} | UNMEASURED | - | - |")
            continue
        result = results.get(slot)
        if not isinstance(result, dict) or result.get("status") != "ok":
            raise ValueError(f"{slot} needs a valid reply or an UNMEASURED entry")
        text = result.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"{slot} has no response text")
        changes = []
        table = [line.strip() for line in text.splitlines() if line.lstrip().startswith("|")]
        for line in table[2:]:  # A column label can itself contain an example arrow.
            severity = line.rstrip("|").rsplit("|", 1)[-1].strip()
            if "→" in severity or "->" in severity:
                changes.append(severity)
        joint = text.rpartition("Joint finding proposed:")[2].strip()
        change = " / ".join(changes) or "See response"
        rows.append(f"| {handle} | [Full response](#{slot}) | {cell(change)} | {cell(joint)} |")
        full.append(f"## {slot}\n\n{text}")

    names = ", ".join(seats[s] for s in missing) or "none"
    rows.extend(["", "Unresolved cross-examinations: " + one_line(unresolved), "", "Slots UNMEASURED: " + names])
    return "\n".join(rows) + "\n\n" + "\n\n".join(full) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("start")
    commands.add_parser("collect").add_argument("batch", nargs="?", choices=("start", "retry"), default="start")
    for name in ("show", "retry"):
        commands.add_parser(name).add_argument("slots", nargs="+")
    commands.add_parser("rollup")
    args = parser.parse_args()
    seats = load("roster.json")
    if args.command == "start":
        dispatch("start", list(seats), seats)
    elif args.command == "retry":
        dispatch("retry", args.slots, seats)
    elif args.command == "collect":
        collect(args.batch, seats)
    else:
        results = load("start.reply")
        if Path("retry.request").is_file() or Path("retry.reply").is_file():
            results.update(load("retry.reply"))
        if args.command == "show":
            check_slots(args.slots, seats)
            for slot in args.slots:
                print(slot, results[slot]["text"])
        else:
            report = render(seats, results, load("notes.json"))
            Path("chair.md").write_text(report, encoding="utf-8")
            print("Verbatim roll-up written to chair.md")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        raise SystemExit(f"panel: {error}") from None

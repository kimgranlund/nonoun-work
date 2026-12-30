#!/usr/bin/env python3
"""Check authored text against the short spelling list from T-1482."""
from collections import Counter
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads(Path(__file__).with_name("spelling.json").read_text())
WORDS = CONFIG["words"]
PATTERN = re.compile(r"\b(?:" + "|".join(map(re.escape, WORDS)) + r")\b", re.I)


def findings(path, text):
    left = Counter({item["phrase"]: item["count"] for item in CONFIG["keep"].get(path, [])})
    for number, line in enumerate(text.splitlines(), 1):
        for phrase in left:
            count = min(left[phrase], line.count(phrase))
            if count:
                line = line.replace(phrase, " ", count)
                left[phrase] -= count
        for match in PATTERN.finditer(line):
            word = match.group()
            yield f"{path}:{number}: {word} -> {WORDS[word.lower()]}"


def check():
    probe = list(findings("new.md", "First line\nUse colour."))
    if probe != ["new.md:2: colour -> color"]:
        raise RuntimeError("spelling check missed its negative control")
    for folder in CONFIG["roots"]:
        base = ROOT / folder
        if not base.is_dir():
            raise ValueError(f"missing spelling scope {folder}")
        for file in sorted(base.rglob("*")):
            if file.is_symlink() or not file.is_file():
                continue
            if "__pycache__" in file.parts or "node_modules" in file.parts:
                continue
            data = file.read_bytes()
            if b"\0" not in data:
                yield from findings(file.relative_to(ROOT).as_posix(), data.decode("utf-8"))


if __name__ == "__main__":
    errors = list(check())
    for error in errors:
        print(error, file=sys.stderr)
    print(f"spelling: {len(errors)} findings")
    sys.exit(bool(errors))

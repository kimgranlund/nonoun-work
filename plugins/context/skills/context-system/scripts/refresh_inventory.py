#!/usr/bin/env python3
"""Rewrite the generated block of an index file from its declared source set, leaving every other byte alone.

Usage: refresh_inventory.py INDEX [INDEX ...] [--check]

An index opts in with two things: a first line `<!-- index: generated; source: GLOB; ... -->` and exactly one block
between `<!-- generated:begin -->` and `<!-- generated:end -->`, each on its own line. GLOB resolves against the index's
folder; its files (not folders) are listed one per line as `- [name](relative/path)`, sorted by relative POSIX path.
Markdown syntax in the name is backslash-escaped and each path segment is percent-encoded, so the link shows the file's
own name and leads to that file: `C#1.md` is listed as `[C#1.md](C%231.md)`.
Text before and after the block is authored and is never rewritten; line endings and the final newline are kept.
No project generator is run.

A fresh index exits 0 and is not rewritten. A stale index is rewritten, or under --check is left unchanged and the run
exits 1, naming the file and the repair command. An authored, undeclared or malformed index is refused (exit 2) and not
rewritten. Standard library only; runs on Python 3.9.
"""
import argparse
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import quote

DECLARATION = re.compile(r'<!-- index: generated; source: (\S+);[^>]*-->')
BEGIN = '<!-- generated:begin -->'
END = '<!-- generated:end -->'
SYNTAX = re.compile(r'[\\`*\[\]<>&~]|(?<![^\W_])_|_(?![^\W_])')  # an underscore inside a word is plain text


class Refused(Exception):
    pass


def block_span(text):
    """Return (start, end) of the bytes between the begin line and the end line, or raise Refused."""
    first = text.splitlines()[0] if text else ''
    m = DECLARATION.fullmatch(first.strip())
    if not m:
        raise Refused('first line is not a generated-index declaration (authored or undeclared index)')
    lines = text.splitlines(keepends=True)
    begins = [i for i, line in enumerate(lines) if line.strip() == BEGIN]
    ends = [i for i, line in enumerate(lines) if line.strip() == END]
    stray = sum(text.count(marker) for marker in (BEGIN, END)) - len(begins) - len(ends)
    if len(begins) != 1 or len(ends) != 1 or stray or ends[0] < begins[0]:
        raise Refused(f'needs exactly one {BEGIN} line followed by one {END} line')
    start = sum(len(line) for line in lines[:begins[0] + 1])
    end = sum(len(line) for line in lines[:ends[0]])
    return m.group(1), start, end


def row(rel):
    label = SYNTAX.sub(r'\\\g<0>', PurePosixPath(rel).name)
    return f'- [{label}]({"/".join(quote(part, safe="") for part in rel.split("/"))})'


def rows(folder, glob, newline):
    pattern = PurePosixPath(glob)
    if pattern.is_absolute() or '..' in pattern.parts:
        raise Refused(f'source {glob} leaves the index folder')
    files = sorted(p.relative_to(folder).as_posix() for p in folder.glob(glob) if p.is_file())
    return ''.join(row(rel) + newline for rel in files)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('index', type=Path, nargs='+')
    ap.add_argument('--check', action='store_true', help='report a stale block without writing (exit 1)')
    args = ap.parse_args(argv)
    worst = 0
    for index in args.index:
        try:
            raw = index.read_bytes()
            text = raw.decode('utf-8')
            glob, start, end = block_span(text)
            newline = '\r\n' if '\r\n' in text else '\n'
            want = rows(index.parent, glob, newline)
        except (OSError, UnicodeDecodeError, Refused) as exc:
            print(f'{index}: refused, not rewritten: {exc}', file=sys.stderr)
            worst = 2
            continue
        if text[start:end] == want:
            print(f'{index}: fresh')
            continue
        if args.check:
            print(f'{index}: stale generated block; repair: python3 scripts/refresh_inventory.py {index}')
            worst = max(worst, 1)
            continue
        index.write_bytes((text[:start] + want + text[end:]).encode('utf-8'))
        print(f'{index}: refreshed')
    return worst


if __name__ == '__main__':
    sys.exit(main())

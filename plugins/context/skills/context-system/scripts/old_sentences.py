#!/usr/bin/env python3
"""After a decision changed, list the sentences that may still say the old thing. A list of hints, never a proof.

Usage: old_sentences.py DECISION --root REPO [--run]

DECISION is a JSON file with the old and the new decision and the words people use for them. It can also name numbers
and lists to count, texts outside the repository, and sentences already known to be old. The format is in
references/review/after-a-decision.md. A command named there runs only with --run, and without a shell.

Exits 0 when it found nothing, 1 when there is something to read, 2 when the file or folder cannot be used.
Changes no file itself. Standard library and git only; runs on Python 3.9; no network.
"""
import argparse
import re
import subprocess
import sys
from collections import Counter
from fnmatch import fnmatchcase
from functools import lru_cache
from pathlib import Path, PurePosixPath

from trials import Refused, holds, is_text, is_texts, listing, load, words

TEXTS = ('.md', '.mdx', '.markdown', '.txt', '.rst', '.adoc')
HISTORY = ('archive', 'history', 'changelog')  # a folder or file of this name, any case, tells what was once true
NUMBERS = ('zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve')
STARTS = re.compile(r'\s*(#{1,6}\s|[-*+]\s|\d+[.)]\s|\||```|~~~|$)')  # a line that does not continue a sentence
ITEM = re.compile(r'\s*(?:[-*+]\s|\d+[.)]\s|\|)\s*(.*)')


@lru_cache()
def stems(text):
    """The words of text in one string, each between spaces and without its ending: release, released and releasing are
    one word. A phrase stands in a text when its string stands in the other."""
    return f' {" ".join(re.sub(r"(?<=[^ ]{3})(?:es|ed|ing|s|e)$", "", w.strip("_")) for w in words(text))} '


def first(text, phrases):
    """Return the first of phrases that text holds, or None. Text is already stems."""
    return next((p for p in phrases if stems(p) in text), None)


def without(text, phrases):
    """Cut phrases out of text, so that "when asked" is not found inside "only when asked"."""
    for phrase in phrases:
        while stems(phrase) in text:
            text = text.replace(stems(phrase), ' | ')
    return text


def sentences(text):
    """Return (line, headings above, sentence). A heading, a list item and a table row never run into the next."""
    out, block, above, fenced = [], [], {}, False

    def flush():
        joined, begins = '', []
        for number, line in block:
            begins.append((len(joined), number))
            joined += line.strip() + ' '
        at = 0
        for end in [m.end() for m in re.finditer(r'[.!?][\'")*_`]*\s+', joined)] + [len(joined)]:
            if words(joined[at:end]):
                line = max(number for begin, number in begins if begin <= at)
                out.append((line, ' '.join(above.values()), joined[at:end].strip()))
            at = end
        block.clear()

    for number, line in enumerate(text.splitlines(), 1):
        if STARTS.match(line):
            flush()
        if re.match(r'\s*(```|~~~)', line):
            fenced = not fenced
        elif words(line):
            block.append((number, line))
        level = 0 if fenced else len(re.match(r'#{0,6}(?=\s)|', line).group())
        if level:
            above = {k: v for k, v in above.items() if k < level}
            flush()
            above[level] = line
    flush()
    return out


def problems(data, files):
    """Return what is missing, of the wrong kind, or matches nothing."""
    out = [f'{key}: write the decision in one sentence' for key in ('old', 'new') if not is_text(data.get(key))]
    out += [f'{key}: needs a list with at least one text' for key in ('about', 'oldWords', 'newWords')
            if not is_texts(data.get(key))]
    out += [f'{key}: needs a list of texts' for key in ('history', 'read', 'outside')
            if key in data and not is_texts(data[key])]
    for key, parts in (('known', ('file', 'text')), ('counts', ('file',))):
        rows = data.get(key, [])
        if not isinstance(rows, list) or not all(isinstance(r, dict) and all(is_text(r.get(p)) for p in parts)
                                                 for r in rows):
            out.append(f'{key}: needs a list of rows with {" and ".join(parts)}')
    if out:
        return out
    for row in data.get('counts', []):
        if is_text(row.get('sentence')) == is_text(row.get('list')):
            out.append(f'counts, {row["file"]}: give either "sentence" or "list"')
        if is_text(row.get('folder')) == is_texts(row.get('command')):
            out.append(f'counts, {row["file"]}: give either "folder" or "command", the command as a list of words')
    for key in ('history', 'read'):
        out += [f'{key}: {p} matches no file' for p in data.get(key, []) if not any(fnmatchcase(f, p) for f in files)]
    out += [f'oldWords: "{p}" holds the new words, so it would never be found' for p in data['oldWords']
            if without(stems(p), data['newWords']) != stems(p)]
    return out


def history(file, patterns):
    """Return the folder name, file name or pattern that makes file history, or None."""
    return next((part for part in PurePosixPath(file).parts if PurePosixPath(part).stem.lower() in HISTORY),
                next((p for p in patterns if fnmatchcase(file, p)), None))


def old_phrases(data):
    """The words people use for the old decision, and every five words in a row that only its sentence has."""
    old = words(data['old'])
    runs = [' '.join(old[i:i + 5]) for i in range(max(1, len(old) - 4))]
    return data['oldWords'] + [r for r in runs if stems(r) not in stems(data['new'])]


def search(data, texts):
    """Return two lists of (rank, file, line, sentence, why): with only the old words, and with old and new words."""
    hits, both, phrases = [], [], old_phrases(data)
    for file, rows in texts.items():
        new_at = [line for line, _, s in rows if first(stems(s), data['newWords'])
                  and not first(without(stems(s), data['newWords']), phrases)]
        for line, above, sentence in rows:
            said = first(without(stems(sentence), data['newWords']), phrases)
            places = (('in the sentence', sentence), ('in a heading above', above), ('in the file path', file))
            subject = next(((rank, where, first(stems(text), data['about'])) for rank, (where, text)
                            in enumerate(places) if first(stems(text), data['about'])), None)
            if not said or not subject:
                continue
            rank, where, about = subject
            why = f'says "{said}"; "{about}" is {where}'
            new = first(stems(sentence), data['newWords'])
            if new:
                why += f'; also has the new words "{new}"'
            elif new_at:
                why += f'; line {new_at[0]} of this file has the new words'
            (both if new else hits).append((rank, file, line, sentence, why))
    return sorted(hits), sorted(both)


def counted(row, root, files, run):
    """Return the names that are really there, or raise Refused with the reason."""
    if is_text(row.get('folder')):
        folder = row['folder'].strip('/') + '/'
        names = {f[len(folder):].split('/')[0] for f in files if f.startswith(folder)}
        names = sorted(n for n in names if fnmatchcase(n, str(row.get('match', '*'))))
        if not names:
            raise Refused(f'nothing in {folder} matches')
        return names
    if not run:
        raise Refused(f'not run, look at it and repeat with --run: {" ".join(row["command"])}')
    try:
        done = subprocess.run(row['command'], cwd=root, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Refused(f'the command did not run: {exc}')
    if done.returncode:
        raise Refused(f'the command failed with exit {done.returncode}')
    return [line.strip() for line in done.stdout.splitlines() if line.strip()]


def listed(text, quote):
    """Return the first cell or label of each item in the first list or table after quote."""
    lines = text.splitlines()
    at = next((i for i, line in enumerate(lines) if holds(line, quote)), None)
    if at is None:
        raise Refused(f'no line holds "{quote}"')
    items = []
    for line in lines[at + 1:]:
        item = ITEM.match(line)
        if re.match(r'\s*\|[\s:|-]+$', line):  # what stands above this line is the head of the table
            items = []
        elif item:
            label = re.sub(r'\[([^]]*)\]\([^)]*\)', r'\1', item.group(1))
            items.append(re.split(r':|\s[-(\u2013\u2014]|\|', label)[0].strip(' `*'))
        elif items and line and not line[0].isspace():
            break
    if not items:
        raise Refused(f'no list after "{quote}"')
    return items


def compare(row, root, files, run):
    """Return (is it the same, what was compared)."""
    if row['file'] not in files:
        raise Refused('no file of this repository')
    text = (root / row['file']).read_text(encoding='utf-8', errors='replace')
    if is_text(row.get('list')):
        items = listed(text, row['list'])
        names = counted(row, root, files, run)
        forms = {n: (words(n), words(PurePosixPath(n).stem)) for n in names}
        missing = [n for n in names if not any(words(i) in forms[n] for i in items)]
        extra = [i for i in items if not any(words(i) in f for f in forms.values())]
        said = [f'not in the list: {", ".join(missing)}'] * bool(missing) + [
            f'only in the list: {", ".join(extra)}'] * bool(extra)
        return not said, f'"{row["list"]}": {"; ".join(said) or f"the list has all {len(names)}"}'
    quote = row['sentence']
    if not holds(text, quote):
        raise Refused(f'does not hold "{quote}"')
    numbers = [int(w) if w.isdecimal() else NUMBERS.index(w) for w in words(re.sub(r'(?<=\d),(?=\d{3})', '', quote))
               if w.isdecimal() or w in NUMBERS]
    if len(numbers) != 1:
        raise Refused(f'quote a part with one number, not {len(numbers)}: "{quote}"')
    names = counted(row, root, files, run)
    real = int(names[0]) if len(names) == 1 and names[0].isdecimal() else len(names)
    return real == numbers[0], f'"{quote}": the text says {numbers[0]}, counted {real}'


def tally(names):
    return ', '.join(f'{name} {n}' for name, n in sorted(Counter(names).items(), key=lambda c: (-c[1], c[0])))


def section(title, lines):
    print(f'\n{title}')
    print('\n'.join(f'- {line}' for line in lines))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('decision')
    ap.add_argument('--root', type=Path, required=True)
    ap.add_argument('--run', action='store_true', help='run the commands that the decision file names for counting')
    args = ap.parse_args(argv)
    try:
        data = load(args.decision, 'changed-decision')
        files = listing(args.root)
        found = problems(data, files) if files else [f'{args.root}: no file there']
        if found:
            raise Refused('\n'.join([args.decision] + found))
    except Refused as exc:
        print(f'refused: {exc}', file=sys.stderr)
        return 2

    past = {f: history(f, data.get('history', [])) for f in files if history(f, data.get('history', []))}
    wanted = [f for f in files if f not in past and (
        f.lower().endswith(TEXTS) or any(fnmatchcase(f, p) for p in data.get('read', [])))]
    texts, unread = {}, []
    for file in wanted:
        try:
            texts[file] = sentences((args.root / file).read_text(encoding='utf-8', errors='replace'))
        except OSError as exc:
            unread.append(f'{file}: {exc.strerror}')
    others = [f for f in files if f not in past and f not in set(wanted)]
    hits, both = search(data, texts)

    print('Hints, not a proof: open each place, read the text around it, and judge it yourself.')
    print(f'Old: {data["old"]}\nNew: {data["new"]}')
    section('Which texts were read', [
        f'read: {len(texts)} text(s), by folder: {tally(f.split("/")[0] if "/" in f else "(root)" for f in texts)}',
        f'left out as history: {len(past)} file(s): {tally(past.values()) or "none"}',
        f'not read, another kind of file: {len(others)}: '
        f'{tally(PurePosixPath(f).suffix or "(no ending)" for f in others) or "none"}',
        *(f'could not be read: {line}' for line in unread)])
    for title, rows in (('May still say the old thing', hits),
                        ('Has the old and the new words, so it may tell of the change; read these last', both)):
        section(f'{title}: {len(rows)}', [
            f'{file}:{line}: {sentence if len(sentence) <= 240 else sentence[:240] + " [...]"}\n  why: {why}'
            for _, file, line, sentence, why in rows] or ['nothing found with these words'])

    wrong = 0
    if data.get('counts'):
        lines = []
        for row in data['counts']:
            try:
                same, says = compare(row, args.root, files, args.run)
                lines.append(f'{"same" if same else "DIFFERS"}: {row["file"]}: {says}')
            except (Refused, OSError) as exc:
                same = False
                lines.append(f'NOT COUNTED: {row["file"]}: {exc}')
            wrong += not same
        section('Counted and compared', lines)

    section('Look at it by hand, outside the repository', data.get('outside') or [
        'none named: ask which texts elsewhere hold this rule, such as a wiki, a memory or an installed skill'])

    missed = []
    for row in data.get('known', []):
        if not any(file == row['file'] and holds(sentence, row['text']) for _, file, _, sentence, _ in hits + both):
            line = next((n for n, _, s in texts.get(row['file'], []) if holds(s, row['text'])), 'not in a text read')
            missed.append(f'{row["file"]}:{line}: {row["text"]}')
    section('Not found by this method', missed + [
        'any other sentence that says the old thing without the words you gave; there is no count of those'])
    return 1 if hits or both or wrong or missed else 0


if __name__ == '__main__':
    sys.exit(main())

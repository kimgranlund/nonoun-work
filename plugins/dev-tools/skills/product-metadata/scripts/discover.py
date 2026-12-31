#!/usr/bin/env python3
"""List the files that may own or carry a product's metadata. Offline, read-only, and it runs no project code.

Usage: discover.py [--counts] <file or folder>...

One line for each file with a hint, as "<path below the folder>: <hints>", those with the most hints first, then the files that
it did not read. --counts prints only how often each hint occurs.
A hint is a pattern in the text. It says where to look, not that the file is the authority, was built, or is public.
Exit 0, or 2 if a name on the command line cannot be read.
"""
import argparse
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
import json_limits

MAX_FILE = 4_000_000
SKIP = {'.git', 'node_modules', '__pycache__', '.venv', 'venv'}
SUFFIXES = {'.html', '.htm', '.js', '.mjs', '.cjs', '.ts', '.mts', '.cts', '.jsx', '.tsx', '.vue', '.svelte', '.astro', '.json',
            '.webmanifest', '.xml', '.txt', '.yml', '.yaml', '.toml', '.md', '.mdx'}
HINTS = {
    'title': r'(?i)<title\b',
    'description': r'(?i)name=["\']description|\bdescription\s*:',
    'canonical': r'(?i)\bcanonicals?\b',
    'locale': r'(?i)\bhreflang\b|og:locale',
    'robots': r'(?i)\bnoindex\b|robots\.txt|x-robots-tag|^user-agent:',
    'sitemap': r'(?i)\bsitemap\b|<urlset',
    'social': r'og:(?:title|url|image)|twitter:(?:card|image|title)',
    'structured-data': r'application/ld\+json|schema\.org',
    'video': r'\bVideoObject\b',
    'store-link': r'chromewebstore\.google\.com|chrome\.google\.com/webstore|figma\.com/community|apps\.apple\.com'
                  r'|play\.google\.com/store|addons\.mozilla\.org|microsoftedge\.microsoft\.com/addons',
    'llms': r'\bllms\.txt\b',
}
MANIFESTS = {'wxt-project', 'figma-manifest'}


def data(text):
    try:
        value = json_limits.loads(text)
    except (ValueError, RecursionError):
        return {}
    return value if isinstance(value, dict) else {}


def hints(file):
    """The hints in one file. OSError or ValueError if it cannot be read as text."""
    if file.is_symlink() or file.stat().st_size > MAX_FILE:
        raise ValueError
    text = file.read_text('utf-8')
    found = [name for name, pattern in HINTS.items() if re.search(pattern, text, re.M)]
    if re.fullmatch(r'wxt\.config\.[cm]?[jt]s', file.name):
        found.append('wxt-project')
        if re.search(r'\bmanifest["\']?\s*[:(]', text):
            found.append('wxt-manifest')
    if file.name == 'package.json' and any('wxt' in (data(text).get(k) or {}) for k in ('dependencies', 'devDependencies')):
        found.append('wxt-project')
    if file.name == 'manifest.json':
        m = data(text)
        editors = m.get('editorType')
        if (all(isinstance(m.get(k), str) for k in ('name', 'api', 'main')) and isinstance(editors, list)
                and {'figma', 'figjam', 'dev', 'slides', 'buzz'} & set(map(str, editors))):
            found.append('figma-manifest')
    return found


def files(start):
    """(name to print, file) for a file, or for the text files below a folder. A linked folder is not followed."""
    if not start.is_dir():
        yield start.name, start
        return
    for folder, below, names in os.walk(start):
        below[:] = set(below) - SKIP
        for name in names:
            if Path(name).suffix.lower() in SUFFIXES:
                yield (Path(folder) / name).relative_to(start).as_posix(), Path(folder) / name


def main():
    parser = argparse.ArgumentParser(description='List the files that may own or carry metadata. Offline and read-only.')
    parser.add_argument('names', nargs='+', type=Path, metavar='file or folder')
    parser.add_argument('--counts', action='store_true', help='print no path, only how often each hint occurs')
    args = parser.parse_args()
    counts, looked, unread, lines, status = Counter(), 0, [], [], 0
    for start in args.names:
        for name, file in files(start):
            looked += 1
            try:
                found = hints(file)
            except (OSError, ValueError):
                unread.append(f'{ascii(name)[1:-1]}: not read')
                status = 2 if file is start else status
                continue
            counts.update(found)
            if found:
                note = ' (publication unknown)' if MANIFESTS & set(found) else ''
                lines.append((-len(found), ascii(name)[1:-1] + ': ' + ', '.join(found) + note))
    if args.counts:
        print(''.join(f'{name}: {n}\n' for name, n in sorted(counts.items())), end='')
    else:
        print(''.join(line + '\n' for line in [line for _, line in sorted(lines)] + sorted(unread)), end='')
    print(f'{looked} files looked at, {len(unread)} not read (a link, larger than 4 MB, or not UTF-8 text).')
    print('Hints only. A manifest shows what the source says, not what was built, approved or published.')
    return status


if __name__ == '__main__':
    sys.exit(main())

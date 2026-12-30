#!/usr/bin/env python3
"""Compare an English guide with its shorter replacement. Exit 1 for hints, 2 for bad input."""
import argparse
import re
import subprocess
from difflib import SequenceMatcher
from pathlib import Path

from old_sentences import NUMBERS, sentences, words

DUTY = re.compile(r"\b(must|shall|should|always|only|require[ds]?|needs? to|has to|have to)\b")
ACTION = re.compile(r"^(add|allow|apply|ask|avoid|check|choose|cite|classify|compare|confirm|"
                    r"count|describe|ensure|give|include|keep|leave|let|limit|list|make|mark|"
                    r"name|omit|place|preserve|put|read|record|reject|remove|report|require|"
                    r"review|run|say|score|set|show|sort|start|state|stop|save|send|store|delete|publish|return|provide|retain|test|use|verify|write)\b")
BAN = re.compile(r"\b(no|not|never|cannot|forbidden|prohibited|avoid|without)\b|n['’]t\b")
NUMBER = re.compile(r"\d+(?:[.]\d+)?%?|\b(?:" + "|".join(NUMBERS) + r")\b")


def signature(sentence):
    text = re.sub(r"^\s*(?:[-+*|]|\d+[.)])(?:\s+|$)", "", sentence).casefold()
    tokens = words(text)
    duty = bool(DUTY.search(text) or any(ACTION.match(" ".join(words(part))) for part in re.split(r"[,;:]", text)))
    return (NUMBER.findall(text), bool(BAN.search(text)), duty), tokens


# Words that begin a condition, an exception or a further duty.
JOINS = {"unless", "if", "when", "while", "until", "before", "after", "not", "only", "except", "without", "and", "or"}


def missing_parts(match, tokens):
    """A shorter substitution can swallow a condition next to a reworded phrase."""
    for op, i, j, a, b in match.get_opcodes():
        part = tokens[i:j]
        if op == "delete" and set(part) - {"a", "an", "the"}:
            yield " ".join(part)
        elif op == "replace" and len(part) > b - a and set(part) & JOINS:
            yield " ".join(part)


def guide(text):
    # Blank marker-only lines before joining paragraphs, retaining source line numbers.
    return sentences(re.sub(r"(?m)^[ \t]*\d+[.)][ \t]*$", "", text))


def source(path, base):
    if not base:
        return path.read_text(encoding="utf-8")

    def git(*args):
        return subprocess.check_output(["git", "-C", str(path.parent), *args]).decode("utf-8")

    commit = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}").strip()
    return git("show", f"{commit}:./{path.name}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path, help="original file, or the current file with --base")
    parser.add_argument("new", type=Path, nargs="?")
    parser.add_argument("--base", help="commit to read the original file from")
    parser.add_argument("--also", type=Path, action="append", default=[], help="another destination (repeatable)")
    args = parser.parse_args(argv)
    if bool(args.base) == bool(args.new):
        parser.error("give OLD NEW or FILE --base COMMIT")
    new = args.new or args.old
    try:
        old = guide(source(args.old, args.base))
        places = [(path, line, *signature(text)) for path in [new, *args.also]
                  for line, _, text in guide(source(path, None))]
    except (OSError, UnicodeError, subprocess.CalledProcessError) as error:
        parser.error(str(error))

    print("Hints only. Read each flagged sentence against the new guide and restore any missing rule.")
    missing, other_hints = 0, []
    for line, _, text in old:
        key, tokens = signature(text)
        if not tokens:
            continue
        best, missing_words = 0, []
        for path, target, candidate, other in places:
            if candidate != key:
                continue
            match = SequenceMatcher(None, tokens, other, autojunk=False)
            # quick_ratio counts words including repeats, regardless of their order.
            if match.quick_ratio() == 1:
                kept = True
            else:
                score = match.ratio()
                if score < 0.9:
                    continue
                dropped = list(missing_parts(match, tokens))
                kept = not dropped
                if dropped and score > best:
                    best, missing_words = score, dropped
            if kept:
                if path != new:
                    print(f"kept {args.old}:{line} -> {path}:{target} {text}")
                break
        else:
            hint = f"hint {args.old}:{line} {text}"
            if missing_words:
                hint += " (missing: " + " / ".join(missing_words) + ")"
            if any(key):
                print(hint)
                missing += 1
            else:
                other_hints.append(hint)
    print(f"{missing} hints with signal words or numbers")
    if other_hints:
        print(f"Other unmatched sentences ({len(other_hints)}). Read these for rules without signal words.")
        print(*other_hints, sep="\n")
    return int(bool(missing or other_hints))


if __name__ == "__main__":
    raise SystemExit(main())

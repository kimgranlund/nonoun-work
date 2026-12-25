"""The faulty example for check_app.py: a board of cards with one fault per check. Do not copy it.

Usage: board.py   a fresh session: reads one command per line, answers one JSON line at the start and per command

- reach: the chat lacks card.remove, and app.json gives no reason
- undo: undoing card.remove puts the card at the end, not back in its place
- writes: save_settings writes a file here, not in files.py
- words: `position` counts from 0 in card.add and from 1 in card.move
"""
import hashlib
import json
from pathlib import Path
import shlex
import sys


def save_settings(path, settings):
    Path(path).write_text(json.dumps(settings), encoding='utf-8')


class Session:
    def __init__(self):
        self.cards, self.undos = [], []

    def add(self, text, position):
        self.cards.insert(int(position), text)
        self.undos.append(lambda: self.cards.remove(text))

    def move(self, text, position):
        before = list(self.cards)
        self.cards.remove(text)
        self.cards.insert(int(position) - 1, text)
        self.undos.append(lambda: setattr(self, 'cards', before))

    def remove(self, text):
        self.cards.remove(text)
        self.undos.append(lambda: self.cards.append(text))

    def undo(self):
        self.undos.pop()()

    def run(self, line):
        name, *words = shlex.split(line)
        commands = {'card.add': self.add, 'card.move': self.move, 'card.remove': self.remove, 'undo': self.undo}
        commands[name](**dict(word.split('=', 1) for word in words))

    def digest(self):
        return hashlib.sha256(json.dumps(self.cards).encode()).hexdigest()


def main():
    session = Session()
    print(json.dumps({'ok': True, 'digest': session.digest()}))
    for line in sys.stdin:
        try:
            session.run(line)
            print(json.dumps({'ok': True, 'digest': session.digest()}))
        except (IndexError, KeyError, TypeError, ValueError) as error:
            print(json.dumps({'ok': False, 'error': repr(error)}))


if __name__ == '__main__':
    main()

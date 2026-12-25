"""The sound example for check_app.py: a to-do list whose every action is a command.

Usage: todo.py   a fresh session: reads one command per line, answers one JSON line at the start and per command
"""
import hashlib
import json
import shlex
import sys

import store


class Refused(Exception):
    pass


def find(items, id):
    for at, item in enumerate(items):
        if item['id'] == id:
            return at
    raise Refused(f'no item {id}')


def add(items, id, text):
    if any(item['id'] == id for item in items):
        raise Refused(f'{id} is taken')
    return items + [{'id': id, 'text': text}]


def rename(items, id, text):
    at = find(items, id)
    return items[:at] + [{'id': id, 'text': text}] + items[at + 1:]


def remove(items, id):
    at = find(items, id)
    return items[:at] + items[at + 1:]


def show(items):
    return items


def export(items, path):
    store.save(path, items)
    return items


COMMANDS = {'item.add': add, 'item.rename': rename, 'item.remove': remove, 'item.list': show, 'list.export': export}


class Session:
    def __init__(self):
        self.items, self.history = [], []

    def run(self, line):
        name, *words = shlex.split(line)
        if name == 'undo':
            if not self.history:
                raise Refused('nothing to undo')
            self.items = self.history.pop()
            return
        if name not in COMMANDS:
            raise Refused(f'no command {name}')
        items = COMMANDS[name](self.items, **dict(word.split('=', 1) for word in words))
        if items != self.items:
            self.history.append(self.items)
            self.items = items

    def digest(self):
        return hashlib.sha256(json.dumps(self.items).encode()).hexdigest()


def main():
    session = Session()
    print(json.dumps({'ok': True, 'digest': session.digest()}))
    for line in sys.stdin:
        try:
            session.run(line)
            print(json.dumps({'ok': True, 'digest': session.digest()}))
        except (Refused, store.Exists, TypeError, ValueError) as error:
            print(json.dumps({'ok': False, 'error': str(error)}))


if __name__ == '__main__':
    main()

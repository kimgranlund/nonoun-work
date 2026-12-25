"""The one place where the sound example writes a file."""
import json
from pathlib import Path


class Exists(Exception):
    pass


def save(path, items):
    if Path(path).exists():
        raise Exists(f'{path} is there already')
    Path(path).write_text(json.dumps(items), encoding='utf-8')

"""The one place where the faulty example should write a file."""
from pathlib import Path


def save(path, text):
    Path(path).write_text(text, encoding='utf-8')

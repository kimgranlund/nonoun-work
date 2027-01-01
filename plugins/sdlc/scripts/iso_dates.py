"""ISO inputs common to Python 3.9 and newer, plus UTC Z on records."""
import datetime
import re

# Require T or a space between day and time on every Python version.
# Leave calendar and range checks to Python.
_STAMP = re.compile(
    r'\d{4}-\d{2}-\d{2}(?:[T ]\d{2}(?::\d{2}){0,2}(?:\.\d{3}(?:\d{3})?)?'
    r'(?:[+-]\d{2}:\d{2}(?::\d{2}(?:\.\d{6})?)?)?)?', re.ASCII)


def day(text):
    date = datetime.date.fromisoformat(text)
    if date.isoformat() != text:
        raise ValueError(f'expected YYYY-MM-DD, got {text!r}')
    return date


def timestamp(text):
    # Older callers may already have normalized Z. For raw ISO records
    # require a time before it, since a lone +00:00 parses as midnight.
    if isinstance(text, str) and len(text) > 11 and text.endswith('Z'):
        text = text[:-1] + '+00:00'
    if not _STAMP.fullmatch(text):
        raise ValueError(f'invalid ISO timestamp: {text!r}')
    return datetime.datetime.fromisoformat(text)

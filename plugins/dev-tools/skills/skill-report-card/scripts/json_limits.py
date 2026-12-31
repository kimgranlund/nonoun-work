# Generated from the SDLC json_limits.py. Keep the skill self-contained.
"""Bound the nesting of JSON records independently of Python's decoder."""
import json

MAX_DEPTH = 100


def loads(raw, *, unique=False):
    repeated = False

    def collect(pairs):
        nonlocal repeated
        obj = dict(pairs)
        if len(obj) != len(pairs):
            if unique:
                raise ValueError('duplicate JSON key')
            repeated = True
        return obj

    value = json.loads(raw, object_pairs_hook=collect)
    # A repeated key can hide a deep value. Count every value in that case,
    # while keeping the decoder's normal last-key-wins result.
    tree = json.loads(raw, object_pairs_hook=lambda pairs: [v for _, v in pairs]) if repeated else value
    level = [tree]
    for _ in range(MAX_DEPTH):
        if not level:
            return value
        level = [x for v in level if isinstance(v, (dict, list)) for x in (v.values() if isinstance(v, dict) else v)]
    if level:
        raise ValueError(f'JSON nested deeper than {MAX_DEPTH} levels')
    return value

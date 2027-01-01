"""Run the subjects of steps.py selftest in their original order."""
import sys

from . import guides, split, lint, guards, routes, next_action, amend_swap, widen, review, lane, verifier, citations, held


def selftest():
    misses = []

    def check(name, cond):
        if cond:
            print(f'ok: {name}')
        else:
            misses.append(name)

    guides.check_lane_guides(check)
    split.selftest(check)
    lane.selftest(check, (lint, guards, routes, next_action, amend_swap, widen, review))
    verifier.selftest(check)
    citations.selftest(check)
    held.selftest(check)

    if misses:
        print('steps selftest: FAIL, these did not hold:', file=sys.stderr)
        for m in misses:
            print(f'  - {m}', file=sys.stderr)
        return 1
    print('steps selftest: PASS')
    return 0

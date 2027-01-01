"""Run the subjects of steps.py selftest in their original order."""
import sys

from . import guides, split, guards, routes, next_action, amend_swap, widen, review, lane, verifier, citations, held


def selftest():
    misses = []

    def check(name, cond):
        if cond:
            print(f'ok: {name}')
        else:
            misses.append(name)

    guides.check_lane_guides(check)
    split.selftest(check)
    guards.selftest(check)
    routes.selftest(check)
    next_action.selftest(check)
    amend_swap.selftest(check)
    widen.selftest(check)
    review.selftest(check)
    lane.selftest(check)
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

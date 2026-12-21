#!/usr/bin/env python3
"""check-muse.py <transcript>: score a MUSE run against the category-average brief.

Runs the plugin's `scripts/calibration_check_muse.py`, which holds the only copy of the matcher and
explains the moves M1 to M6. It is found relative to this file, never the working directory or PATH.
Stdlib only.
Usage: check-muse.py <transcript-file>     (0 = every required move made, 1 = a move is missing,
                                            2 = wrong usage or the matcher was not found)
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MATCHER = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "scripts", "calibration_check_muse.py"))

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: check-muse.py <transcript-file>", file=sys.stderr)
        sys.exit(2)
    if not os.path.isfile(MATCHER):
        print(f"check-muse.py: matcher not found: {MATCHER}", file=sys.stderr)
        sys.exit(2)
    sys.exit(runpy.run_path(MATCHER)["report"](sys.argv[1]))

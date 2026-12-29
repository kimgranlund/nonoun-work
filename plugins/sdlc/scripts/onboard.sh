#!/bin/sh
# Set up SDLC in this repository from a terminal, without an agent (T-1400). Run it inside the repository:
#   sh onboard.sh [live|hybrid|factory]
# It asks how you want to work and hands the answer to onboard.py, which holds every rule and writes every file.
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd) || exit 1
mode=${1:-}
if [ -z "$mode" ]; then
  python3 "$here/onboard.py" ask
  case $? in
    0) printf 'Your answer: '; read -r mode ;;
    3) ;; # nothing to ask, and onboard.py has said why
    *) exit 1 ;;
  esac
fi
exec python3 "$here/onboard.py" start ${mode:+--mode "$mode"}

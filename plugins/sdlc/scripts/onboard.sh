#!/bin/sh
# Set up SDLC in this repository from a terminal, without an agent (T-1400). Run it inside the repository:
#   sh onboard.sh [live|hybrid|factory]
# It asks how you want to work and hands the answer to onboard.py, which holds every rule and writes every file.
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd) || exit 1
no_answer() {
  echo "onboard.sh: $1, so nothing was written" >&2
  for choice in live hybrid factory; do
    printf 'python3 "%s/onboard.py" start --mode %s\n' "$here" "$choice" >&2
  done
  exit 1
}
mode=${1:-}
if [ -z "$mode" ]; then
  python3 "$here/onboard.py" ask
  case $? in
    0) ;;
    3) exec python3 "$here/onboard.py" start ;; # nothing to ask, and onboard.py has said why
    *) exit 1 ;;
  esac
  for try in 1 2 3; do
    printf 'Your answer: '
    read -r mode || [ -n "$mode" ] || no_answer 'no answer'
    [ -n "$mode" ] || no_answer 'no answer'
    python3 "$here/onboard.py" start --mode="$mode" # exit 2: that is no mode, and onboard.py has said so
    rc=$?
    [ "$rc" = 2 ] || exit "$rc"
  done
  no_answer "no mode after $try answers"
fi
exec python3 "$here/onboard.py" start --mode="$mode"

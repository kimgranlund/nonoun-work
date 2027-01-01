"""Driver scripts shared by the fanout cases."""
STUB = r'''#!/usr/bin/env bash
set -eu
[ "${SDLC_HEADLESS:-}" = 1 ] || { echo "SDLC_HEADLESS not set" >&2; exit 1; }
[ "${SDLC_ROLE:-}" = factory ] || { echo "SDLC_ROLE not factory" >&2; exit 1; }
[ "${BASH_DEFAULT_TIMEOUT_MS:-}" = 3600000 ] || { echo "BASH_DEFAULT_TIMEOUT_MS not 3600000" >&2; exit 1; }
[ "${BASH_MAX_TIMEOUT_MS:-}" = 3600000 ] || { echo "BASH_MAX_TIMEOUT_MS not 3600000" >&2; exit 1; }
echo "$FANOUT_TICKET" >"$FANOUT_TICKET.txt"
ls >"$FANOUT_TICKET.saw"
printf '## Warnings\nNone\n\n## Follow-ups\nNone\n' >"$FANOUT_ROOT/$FANOUT_SLUG/filer-L1.md"
if [ "$FANOUT_TICKET" = T-0003 ]; then touch RED; fi
if [ "$FANOUT_TICKET" = T-0002 ]; then
  i=0
  until git cat-file -e "$FANOUT_INTEGRATION:T-0001.txt" 2>/dev/null; do
    i=$((i + 1))
    [ "$i" -le 600 ] || { echo "timed out waiting for T-0001.txt on $FANOUT_INTEGRATION" >&2; exit 1; }
    sleep 0.1
  done
fi
'''

# A driver that leaves a dead-owner run.sh tmp prefix in the lane, as a SIGKILLed last role run would.
REAP_STUB = r'''#!/usr/bin/env bash
set -eu
git worktree add -q --detach "$PWD/.worktrees/tmp/builder-$DEADPID/w" HEAD
echo "$FANOUT_TICKET" >"$FANOUT_TICKET.txt"
printf '## Warnings\nNone\n\n## Follow-ups\nNone\n' >"$FANOUT_ROOT/$FANOUT_SLUG/filer-L1.md"
'''

# Case 13: alpha (T-0001) and beta (T-0002) edit far-apart lines of one root file. Alpha's driver holds
# until beta logs its wait on alpha, so the run only merges both when fanout makes beta wait for alpha.
# Files are rewritten through a temp file and mv, never sed -i (macOS and GNU sed differ).
OVERLAP_STUB = r'''#!/usr/bin/env bash
set -eu
printf '## Warnings\nNone\n\n## Follow-ups\nNone\n' >"$FANOUT_ROOT/$FANOUT_SLUG/filer-L1.md"
if [ "$FANOUT_TICKET" = T-0001 ]; then
  { echo 'top alpha'; tail -n +2 shared.txt; } >shared.txt.tmp
  mv shared.txt.tmp shared.txt
  i=0
  until grep -qF '[beta] T-0002 waiting for lane alpha (overlap: shared.txt)' ../logs/fanout.log 2>/dev/null; do
    i=$((i + 1))
    [ "$i" -le 600 ] || { echo "timed out waiting for beta to log its wait on alpha" >&2; exit 1; }
    sleep 0.1
  done
fi
if [ "$FANOUT_TICKET" = T-0002 ]; then
  i=0
  until [ "$(head -n 1 ../alpha/shared.txt 2>/dev/null)" = 'top alpha' ]; do
    i=$((i + 1))
    [ "$i" -le 600 ] || { echo "timed out waiting for top alpha in ../alpha/shared.txt" >&2; exit 1; }
    sleep 0.1
  done
  { sed '$d' shared.txt; echo 'bottom beta'; } >shared.txt.tmp
  mv shared.txt.tmp shared.txt
fi
'''

#!/usr/bin/env bash
# Usage: migrate-worktrees.sh [--apply]   run once per consumer repo, from its main checkout root
#        migrate-worktrees.sh --selftest  prove it on a throwaway fixture repo
# T-1254: SDLC puts every worktree in the sibling root outside the repo, <main checkout parent>/<name>.wt/
# (a lanes_root: or worktree_root: line in .sdlc/config overrides it, Destinations in scripts/wtroot.py). Before it,
# lanes and role trees lived in the legacy sibling <main checkout parent>/<name>.worktrees/ (T-0563), <main checkout>/.claude/worktrees/ (0.23.0
# and 0.23.1, T-0550) or <main checkout>/.worktrees/ (before 0.23.0). Nothing moves until you run this with --apply.
# A dry run (the default) prints each planned step and changes nothing; --apply acts. Idempotent: a second run finds
# nothing to move and changes nothing.
#   1. Each worktree SDLC made under a legacy root moves to the same relative path under its root (wtroot.py dest: a lane
#      to the folder lanes.py probe names, a role's tree to <wtroot.py root>/tmp) with git worktree move (never mv):
#      `move <legacy>/<rel> -> <root>/<rel>`. It is skipped and reported (`skip <legacy>/<rel>: <why>`) when it is Claude
#      Code's own tree (.claude/worktrees/agent-*) or another host's; when SDLC did not provably make it (T-1279,
#      lanes.py moved_by: a whole .lane.json that matches the tree, or a whole .owner.json in its tmp/<name>/; a missing,
#      malformed or mismatched record keeps the tree, and a folder name is never proof, so an unmarked run.sh prefix is
#      left to reap-tmp-worktrees.sh); when it is locked (a running lane), has uncommitted changes (git status
#      --porcelain), has a live owner (a *.running marker under it, or an .owner.json whose pid or run is live), is a lane
#      whose branch has not landed on the main branch (lanes.py landed: ancestor or every changed file equal) or is in use
#      by a process (its command line or working directory); or when its destination is taken, by another planned tree too,
#      lies in another checkout, or has a symlink, a file or an unwritable folder above it (lanes.py move_blocked).
#      The plan is made for every tree first. --apply runs all of these checks again right before each move.
#      After a successful move, and only then, the lane's .lane.json gets its new path, a role tree's .owner.json follows it, and a moved lane whose ticket has a `worktree:` line naming the old path gets the new one, relative to the main
#      checkout (`ticket <id>: worktree: ../<name>.wt/<rel>`, through tickets.py branch; T-0575).
#   2. tickets.py --root .sdlc tidy (T-0544) lists, or with --apply moves, loose .sdlc/ entries into .sdlc/archive/.
#   3. Unregistered folders under a legacy root stay where they are and are listed (`left in place: <path>`).
#   4. With --apply, the folders a move emptied go, and so does an empty .worktrees/ or <name>.worktrees/;
#      .claude/worktrees/ itself stays (Claude Code's own, host-owned folder). No other folder is touched.
# The last line is `nothing to move` when no worktree is planned to move (skips included).
# Read paths keep accepting every legacy root, so a skipped lane still lands; rerun after it lands.
# A bare clone (core.bare, lanes beside the bare dir, T-0561) has no main checkout: run from the bare dir or any lane,
# it prints `bare clone: worktree root <path>` (wtroot.py dest .) and `nothing to move`, changes nothing, and exits 0.
# Exit 0 when the run finished (skips included), 2 on a usage error or when not run from the main checkout root.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

migrate() {
  local apply=0 top cwd main common line p b rel dest home kind why planned=0 root src dir have
  [[ "${1:-}" == --apply ]] && apply=1
  if git rev-parse --git-dir >/dev/null 2>&1 && [[ "$(git config --bool core.bare 2>/dev/null)" == true ]]; then
    echo "bare clone: worktree root $(python3 "$here/wtroot.py" dest .)"
    echo "nothing to move"
    return 0
  fi
  top=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "migrate-worktrees.sh: not a git repository" >&2; return 2; }
  cwd=$(pwd -P)
  common=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null)
  if [[ "$(cd "$top" && pwd -P)" != "$cwd" || "${common##*/}" != .git || "$(cd "${common%/.git}" && pwd -P)" != "$cwd" ]]; then
    echo "migrate-worktrees.sh: run it from the main checkout root (the folder holding .git), not $cwd" >&2
    return 2
  fi
  top=$cwd
  root=$(python3 "$here/wtroot.py" dest . --cwd "$top") || { echo "migrate-worktrees.sh: wtroot.py dest failed" >&2; return 2; }
  root=$(phys "$root")
  why=$(blocked "$top"); [[ -z "$why" ]] || { echo "migrate-worktrees.sh: $why" >&2; return 2; }
  at() { case "$1" in ../*) echo "${top%/*}/${1#../}" ;; *) echo "$top/$1" ;; esac; }  # the path of a legacy root

  # the base a lane must have landed on is the repo's default branch (tickets.py default_branch order: origin/HEAD's
  # target, main, master), not the primary checkout's branch, which may be a long-lived non-default one (T-0569)
  main=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null); main=${main#origin/}
  if [[ -z "$main" ]] || ! git rev-parse --verify --quiet "refs/heads/$main^{commit}" >/dev/null; then
    main=""
    for b in main master; do
      if git rev-parse --verify --quiet "refs/heads/$b^{commit}" >/dev/null; then main=$b; break; fi
    done
  fi
  [[ -n "$main" ]] || main=$(git worktree list --porcelain | sed -n '1,/^$/s/^branch refs\/heads\///p' | head -n1)
  # the legacy roots this run reads; one that is the root itself (a config line naming it) has nothing to move
  local -a legacy=()
  for src in .claude/worktrees .worktrees "../${top##*/}.worktrees"; do  # the legacy roots
    dir=$(at "$src")
    [[ "$dir" == "$root" || "$root" == "$dir/"* ]] || legacy+=("$src")
  done
  local -a paths=() srcs=() plan=()
  while IFS= read -r line; do
    p="${line#worktree }"
    p=$(cd "$p" 2>/dev/null && pwd -P || printf '%s' "$p")
    for src in "${legacy[@]}"; do
      if [[ "$p" == "$(at "$src")/"* ]]; then paths+=("$p"); srcs+=("$src"); fi
    done
  done < <(git worktree list --porcelain | grep '^worktree ')

  # judge <i>: sets why (empty: tree i may move), rel, dest, home and kind, from the state on disk now
  judge() {
    local owner lock
    p=${paths[$1]}; src=${srcs[$1]}; rel=${p#"$(at "$src")/"}; why="" owner="" dest="" home="" kind="" b="" lock=""
    { IFS= read -r owner; IFS= read -r dest; IFS= read -r home; IFS= read -r kind; IFS= read -r b; IFS= read -r lock; } < <(facts "$top" "$p" "$rel")
    if [[ "$src" == .claude/worktrees && "$rel" == agent-* ]]; then why="Claude Code's own worktree"  # host-owned
    elif [[ -z "$dest" ]]; then why="cannot tell who owns it"
    elif [[ -n "$owner" ]]; then why=$owner  # MANAGED-ONLY
    elif [[ -n "$lock" ]]; then why="locked (a running lane)"
    elif [[ -n "$(git -C "$p" status --porcelain 2>/dev/null)" ]]; then why="uncommitted changes"
    elif why=$(live_owner "$p"); [[ -n "$why" ]]; then :
    elif [[ -n "$b" && -n "$main" && "$b" != "$main" ]] && ! landed "$top" "$b" "$main"; then why="branch $b has not landed on $main"
    else why=$(used "$p" "$top" "$rel" "$kind")
    fi
    [[ -z "$why" ]]
  }

  local i j n=${#paths[@]} taken=$'\n'
  for (( i = 0; i < n; i++ )); do
    judge "$i"
    [[ "$home" == "$(at "$src")" || "$home" == "$(at "$src")/"* ]] && continue  # AT-HOME: its root is this legacy root
    [[ -z "$why" ]] || { echo "skip $src/$rel: $why"; continue; }
    if [[ "$taken" == *$'\n'"$dest"$'\n'* ]]; then echo "skip $src/$rel: destination $dest is planned for another tree"; continue; fi  # ONE-EACH
    taken+="$dest"$'\n'; planned=1
    if (( apply )); then plan+=("$i"); else echo "would move $src/$rel -> $dest"; retarget "$top" "$p" "$dest"; fi
  done
  for (( j = 0; j < ${#plan[@]}; j++ )); do
    judge "${plan[j]}" || { echo "skip $src/$rel: $why"; continue; }  # CHECK-AGAIN
    echo "move $src/$rel -> $dest"
    have=${dest%/*}; while [[ ! -d "$have" ]]; do have=${have%/*}; done
    mkdir -p "${dest%/*}"
    if ! git worktree move "$p" "$dest" 2>/dev/null; then
      dir=${dest%/*}; while [[ "$dir" != "$have" ]] && rmdir "$dir" 2>/dev/null; do dir=${dir%/*}; done  # NO-LEFTOVER
      echo "skip $src/$rel: git worktree move failed"
      continue
    fi
    repath "$dest" || echo "$dest: .lane.json path not updated"
    [[ "$kind" != runner ]] || carry_owner "$(at "$src")" "$home" "$rel"  # CARRY-OWNER
    dir=$(dirname "$p")
    while [[ "$dir" == "$(at "$src")/"* ]] && rmdir "$dir" 2>/dev/null; do dir=$(dirname "$dir"); done
    retarget "$top" "$p" "$dest"
  done

  if [[ -d .sdlc ]]; then
    local tidy
    if (( apply )); then tidy=$(python3 "$here/tickets.py" --root .sdlc tidy --apply 2>&1); else tidy=$(python3 "$here/tickets.py" --root .sdlc tidy 2>&1); fi
    [[ "$tidy" == "nothing to tidy" ]] || printf 'tickets.py tidy:\n%s\n' "$tidy"
  fi

  local d d2 reg
  for src in "${legacy[@]}"; do
    dir=$(at "$src")
    [[ -d "$dir" ]] || continue
    reg=$(git worktree list --porcelain | sed -n 's/^worktree //p' | grep -F "$dir/")
    # A depth-1 folder that holds registered worktrees (fanout/, tmp/) is listed through its children instead.
    for d in "$dir"/*/; do
      [[ -d "$d" ]] || continue
      d=$(cd "$d" && pwd -P)
      case $(relation "$d" "$reg") in
        none) echo "left in place: $src/${d#"$dir/"} (not a registered worktree)" ;;
        holds)
          for d2 in "$d"/*/; do
            [[ -d "$d2" ]] || continue
            d2=$(cd "$d2" && pwd -P)
            [[ "${d2##*/}" == logs || $(relation "$d2" "$reg") != none ]] || echo "left in place: $src/${d2#"$dir/"} (not a registered worktree)"
          done ;;
      esac
    done
    if (( apply )) && [[ "$src" != .claude/worktrees ]]; then
      rmdir "$dir" 2>/dev/null
      [[ -d "$dir" ]] && echo "kept $src/: it is not empty"
    fi
  done
  (( planned )) || echo "nothing to move"
  return 0
}

# retarget <top> <old path> <new path>: each ticket under <top>/.sdlc whose worktree: line names the old path gets the
# new one, relative to the main checkout as lanes.py open writes it, through tickets.py branch (T-0575), so tickets.py
# check stays quiet. A dry run prints what it would set.
retarget() {
  [[ -d "$1/.sdlc" ]] || return 0
  local id br rel res
  while IFS=$'\t' read -r id br rel; do
    [[ -n "$id" ]] || continue
    if (( apply )); then
      res=$(cd "$1" && python3 "$here/tickets.py" --root .sdlc branch "$id" "$br" --worktree "$rel" 2>&1) \
        && echo "ticket $id: worktree: $rel" || echo "ticket $id: worktree: not rewritten: $res"
    else
      echo "would set ticket $id: worktree: $rel"
    fi
  done < <(python3 - "$here" "$1" "$2" "$3" <<'PY'
import os, pathlib, sys
sys.path.insert(0, sys.argv[1])
import tickets
top, old, new = sys.argv[2:5]
rel = os.path.relpath(new, top)
try:
    ts = tickets.load(tickets.layout_paths(pathlib.Path(top, '.sdlc')).tickets)
except tickets.Fail as e:
    sys.exit('tickets.py: %s' % e)
for slug, m in ts:
    wt, br = (m.get(k).strip() if isinstance(m.get(k), str) else '' for k in ('worktree', 'branch'))
    if wt and br and m.get('id') and os.path.normpath(os.path.join(top, wt)) == os.path.normpath(old):
        print('%s\t%s\t%s' % (m['id'], br, rel))
PY
)
}

# phys <path>: physical path, resolving the deepest existing ancestor, so a missing path still compares.
phys() {
  local p="$1" rest="" r
  while [[ "$p" == /?* && ! -d "$p" ]]; do rest="/${p##*/}$rest"; p="${p%/*}"; done
  r=$(cd "${p:-/}" 2>/dev/null && pwd -P) || { printf '%s\n' "$1"; return 0; }
  printf '%s%s\n' "${r%/}" "$rest"
}

# relation <dir> <registered paths>: is (a registered worktree), in (inside one), holds (one inside it), or none.
relation() {
  local w
  while IFS= read -r w; do
    [[ -n "$w" ]] || continue
    w=$(cd "$w" 2>/dev/null && pwd -P || printf '%s' "$w")
    [[ "$1" == "$w" ]] && { echo is; return; }
    [[ "$1" == "$w"/* ]] && { echo in; return; }
    [[ "$w" == "$1"/* ]] && { echo holds; return; }
  done <<<"$2"
  echo none
}

# live_owner <worktree path>: prints why the tree has a live owner, else nothing (moved_by reads a role folder's marker).
live_owner() {
  local p=$1 f pid
  f=$(find "$p" -path "$p/node_modules" -prune -o -name '*.running' -print -quit 2>/dev/null)
  [[ -n "$f" ]] && { echo "live owner (${f#"$p/"})"; return; }
  if [[ -f "$p/.owner.json" ]]; then
    pid=$(sed -n 's/.*"pid":\([0-9]*\).*/\1/p' "$p/.owner.json")
    [[ -n "$pid" ]] && ps -p "$pid" >/dev/null 2>&1 && { echo "live owner (pid $pid)"; return; }
  fi
}

# facts <top> <worktree path> <rel>: six lines: why SDLC may not move the tree, or none (lanes.py moved_by); its
# destination and the root that is under; lane or runner; its branch; and a word when it is locked. No output when a check fails.
facts() {
  python3 - "$here" "$@" 2>/dev/null <<'PY'
import os, sys
sys.path.insert(0, sys.argv[1])
import lanes, wtroot
ctx, path, rel = lanes.Ctx(sys.argv[2]), sys.argv[3], sys.argv[4]
kind, why = lanes.moved_by(ctx, path)
home = os.path.realpath(wtroot.destination('.', ctx.top, kind == 'runner'))
w = next((w for w in ctx.wts if lanes.samepath(w['path'], path)), {})
print('\n'.join([why or '', os.path.join(home, rel), home, kind or '', w.get('branch') or '', '' if w.get('locked') is None else 'locked']))
PY
}

# blocked <top>: prints why no tree can be made under the worktree root (lanes.py root_blocked), else nothing.
blocked() {
  python3 - "$here" "$1" 2>/dev/null <<'PY' || echo "cannot check the worktree root"
import sys
sys.path.insert(0, sys.argv[1])
import lanes
print(lanes.root_blocked(lanes.Ctx(sys.argv[2])) or '', end='')
PY
}

# carry_owner <legacy root> <root> <rel>: the .owner.json of the role folder tmp/<name>/ follows the tree that left it, and
# goes from the old folder once nothing else is there. A tree that is the folder itself took the file along.
carry_owner() {
  local name=${3#tmp/}
  name=${name%%/*}
  local from="$1/tmp/$name" to="$2/tmp/$name"
  [[ -f "$from/.owner.json" ]] || return 0
  [[ -e "$to/.owner.json" ]] || cp -p "$from/.owner.json" "$to/.owner.json" || return 0
  [[ "$(ls -A "$from")" != .owner.json ]] || rm "$from/.owner.json"
}

# used <worktree path> <top> <rel> <lane or runner>: prints which process uses the tree, by command line or working
# directory, or why the tree may not go to its destination (lanes.py move_blocked), else nothing. The path goes through
# stdin: on this check's own command line it would match itself.
used() {
  printf '%s' "$1" | python3 -c '
import sys
sys.path.insert(0, sys.argv[1])
import lanes, wtroot
top, rel, runner, path = sys.argv[2], sys.argv[3], sys.argv[4] == "runner", sys.stdin.read()
pid = lanes.in_use(path) or lanes.cwd_user(path)
if pid:
    print("cannot tell whether a process uses it" if pid == "?" else "in use by pid %s" % pid)
else:
    print(lanes.move_blocked(lanes.Ctx(top), *(wtroot.destination(r, top, runner) for r in (rel, "."))) or "", end="")
' "$here" "$2" "$3" "$4" 2>/dev/null || echo "cannot tell whether a process uses it or its destination is free"
}

# repath <worktree path>: write the moved lane's new path into its .lane.json, when it has one.
repath() {
  [[ -f "$1/.lane.json" ]] || return 0
  python3 - "$here" "$1" <<'PY'
import os, sys
sys.path.insert(0, sys.argv[1])
import lanes
rec = lanes.read_json(os.path.join(sys.argv[2], lanes.RECORD))
lanes.write_record(sys.argv[2], dict(rec, path=sys.argv[2]))
PY
}

# landed <top> <branch> <main>: exit 0 when lanes.py's landed test says ancestor, pr merged or content.
landed() {
  python3 - "$here" "$1" "$2" "$3" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
import lanes
how, _ = lanes.landed(sys.argv[2], 'refs/heads/' + sys.argv[3], 'refs/heads/' + sys.argv[4], branch=sys.argv[3], pr=False)
sys.exit(0 if how in ('ancestor', 'pr merged', 'content') else 1)
PY
}

selftest() {
  local t r s fails=0 out ck snap1 snap2 me rc name dead
  me="$here/migrate-worktrees.sh"
  t=$(mktemp -d "${TMPDIR:-/tmp}/migrate-selftest.XXXXXX") || return 1
  t=$(cd "$t" && pwd -P)
  # T-1279: private to this run: home, temp folder and git config, and a gh that answers nothing
  mkdir -p "$t/home" "$t/tmp" "$t/stub" && : >"$t/gitconfig"
  printf '#!/bin/sh\necho "[]"\n' >"$t/stub/gh" && chmod +x "$t/stub/gh"
  unset CODEX_HOME CODEX_THREAD_ID CLAUDECODE GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
  export HOME="$t/home" TMPDIR="$t/tmp" GIT_CONFIG_GLOBAL="$t/gitconfig" GIT_CONFIG_NOSYSTEM=1 PATH="$t/stub:$PATH"
  export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
  r="$t/repo"; s="$t/repo.wt"
  # shellcheck disable=SC2329,SC2317  # invoked through the trap
  cleanup() { rm -rf "$t"; }
  trap cleanup RETURN
  ok() { echo "ok: $1"; }
  bad() { echo "FAIL: $1"; fails=$((fails + 1)); }
  g() { git -C "$r" -c user.name=t -c user.email=t@t "$@" >/dev/null 2>&1; }
  listed() { git -C "$r" worktree list --porcelain | grep -qxF "worktree $1"; }
  state() {  # worktree list, files under both legacy roots, the sibling root and .sdlc, .gitignore, status
    git -C "$r" worktree list --porcelain
    (cd "$r" && find .worktrees .claude .sdlc -print 2>/dev/null | sort)
    (cd "$t" && find repo.wt repo.worktrees -print 2>/dev/null | sort)
    cat "$r/.gitignore"; git -C "$r" status --porcelain; cat "$r"/.sdlc/tickets/c-clean/handoff.md
    find "$t" -name .lane.json -not -path '*/.git/*' -exec cat {} + 2>/dev/null
  }
  rec() { printf '{"lane": "%s", "branch": "lane/%s", "kind": "fanout", "path": "%s"}\n' "${1##*/}" "${1##*/}" "$1" >"$1/.lane.json"; }
  mkdir -p "$r" && git -C "$r" init -q -b main
  L=.claude/worktrees  # the legacy 0.23 root; Claude Code's agent-* trees in it are host-owned
  printf '.worktrees/\n%s/\n.sdlc/runtime/\n*.running\n.lane.json\n.owner.json\n' "$L" >"$r/.gitignore"
  mkdir -p "$r/.sdlc" && echo x >"$r/.sdlc/stray-notes.txt" && : >"$r/.sdlc/config"
  tk() { (cd "$r" && python3 "$here/tickets.py" --root .sdlc "$@" 2>&1); }
  tk new feature c-clean "C clean" >/dev/null && tk claim T-0001 --by claude >/dev/null
  g add -A && g commit -q -m init
  # .worktrees/ (before 0.23.0): clean, dirty, live, ahead; the legacy .claude/worktrees/ (0.23): clean, locked, ahead, agent-x,
  # a run.sh tmp prefix, and a lane whose destination already exists
  for name in clean dirty live ahead; do g worktree add -q -b "lane/$name" "$r/.worktrees/$name"; rec "$r/.worktrees/$name"; done
  for name in c-clean c-locked c-ahead agent-x taken; do g worktree add -q -b "lane/$name" "$r/$L/$name"; [[ $name == agent-x ]] || rec "$r/$L/$name"; done
  dead=$(bash -c 'echo $$')
  g worktree add -q --detach "$r/$L/tmp/builder-$dead/w" HEAD
  python3 "$here/wtroot.py" mark "$r/$L/tmp/builder-$dead" --pid "$dead" --role builder-L1
  g worktree lock "$r/$L/c-locked"
  # T-0575: the c-clean lane's ticket names its legacy path, as lanes.py open wrote it before T-0563
  tk branch T-0001 lane/c-clean --worktree $L/c-clean >/dev/null && g add -A && g commit -q -m "lane c-clean"
  ck=$(tk check)
  [[ "$ck" == *'worktree:'* ]] && bad "control: check is quiet for the ticket of a registered legacy lane: $ck" \
    || ok "control: check is quiet for the ticket of a registered legacy lane"
  mkdir -p "$s/taken" && echo occupied >"$s/taken/f.txt"
  echo new >"$r/.worktrees/ahead/ahead.txt" && g -C "$r/.worktrees/ahead" add ahead.txt && g -C "$r/.worktrees/ahead" commit -q -m "not landed"
  echo new >"$r/$L/c-ahead/c.txt" && g -C "$r/$L/c-ahead" add c.txt && g -C "$r/$L/c-ahead" commit -q -m "not landed"
  echo scratch >"$r/.worktrees/dirty/untracked.txt"
  mkdir -p "$r/.worktrees/live/.sdlc/runtime/tasks/x" && echo 1 >"$r/.worktrees/live/.sdlc/runtime/tasks/x/builder-L1.running"
  mkdir -p "$r/.worktrees/handmade" && echo keep >"$r/.worktrees/handmade/notes.txt"
  mkdir -p "$r/$L/host" && echo '{}' >"$r/$L/host/h.lane.json"

  out=$(cd "$t" && bash "$me" 2>&1); rc=$?
  [[ $rc -eq 2 && "$out" == *'not a git repository'* ]] && ok "outside a repository it refuses with exit 2" || bad "outside a repository it refuses with exit 2"
  out=$(cd "$r/.worktrees/clean" && bash "$me" 2>&1); rc=$?
  [[ $rc -eq 2 && "$out" == *'main checkout root'* ]] && ok "from a lane it refuses with exit 2 naming the main checkout root" || bad "from a lane it refuses with exit 2 naming the main checkout root"

  snap1=$(state)
  out=$(cd "$r" && bash "$me" 2>&1); rc=$?
  snap2=$(state)
  [[ $rc -eq 0 && "$snap1" == "$snap2" ]] && ok "dry run exits 0 and changes nothing" || bad "dry run exits 0 and changes nothing"
  [[ "$out" == *"would move .worktrees/clean -> $s/clean"* && "$out" == *"would move $L/c-clean -> $s/c-clean"* ]] \
    && ok "dry run plans a move from each legacy root to the sibling root" || bad "dry run plans a move from each legacy root to the sibling root: $out"
  [[ "$out" == *'stray-notes.txt -> archive/stray-notes.txt'* ]] && ok "dry run lists the tidy move of a loose .sdlc file" || bad "dry run lists the tidy move of a loose .sdlc file"

  out=$(cd "$r" && bash "$me" --apply 2>&1); rc=$?
  [[ $rc -eq 0 ]] && ok "apply exits 0" || bad "apply exits 0: $out"
  listed "$s/clean" && [[ ! -e "$r/.worktrees/clean" ]] \
    && ok "a clean landed .worktrees/ lane moves with git worktree move and git worktree list shows the sibling path" \
    || bad "a clean landed .worktrees/ lane moves with git worktree move and git worktree list shows the sibling path"
  listed "$s/c-clean" && [[ ! -e "$r/$L/c-clean" ]] \
    && ok "a clean landed $L/ lane moves to the sibling root" || bad "a clean landed $L/ lane moves to the sibling root"
  [[ "$out" == *'ticket T-0001: worktree: ../repo.wt/c-clean'* ]] && grep -qx 'worktree: ../repo.wt/c-clean' "$r/.sdlc/tickets/c-clean/handoff.md" \
    && ok "a moved lane's ticket worktree: line names the new path, relative to the main checkout" \
    || bad "a moved lane's ticket worktree: line names the new path, relative to the main checkout: $(grep '^worktree:' "$r/.sdlc/tickets/c-clean/handoff.md") $out"
  ck=$(tk check)
  [[ "$ck" != *'worktree:'* ]] && ok "tickets.py check prints no worktree warning for the moved lane" \
    || bad "tickets.py check prints no worktree warning for the moved lane: $ck"
  listed "$s/tmp/builder-$dead/w" && [[ -f "$s/tmp/builder-$dead/.owner.json" && ! -e "$r/$L/tmp" ]] \
    && ok "a dead role's marked tree moves under the sibling tmp/ and its .owner.json follows" \
    || bad "a dead role's marked tree moves under the sibling tmp/ and its .owner.json follows: $out"
  [[ "$out" == *"skip $L/agent-x: Claude Code's own worktree"* ]] && listed "$r/$L/agent-x" \
    && ok "a Claude-owned agent-* tree is skipped and reported (negative control)" || bad "a Claude-owned agent-* tree is skipped and reported (negative control)"
  [[ "$out" == *"skip $L/c-locked: locked (a running lane)"* ]] && listed "$r/$L/c-locked" \
    && ok "a locked tree is skipped and reported (negative control)" || bad "a locked tree is skipped and reported (negative control)"
  [[ "$out" == *'skip .worktrees/dirty: uncommitted changes'* && -d "$r/.worktrees/dirty" ]] \
    && ok "a dirty tree is skipped and reported (negative control)" || bad "a dirty tree is skipped and reported (negative control)"
  [[ "$out" == *'skip .worktrees/live: live owner'* && -d "$r/.worktrees/live" ]] \
    && ok "a live tree (a .running marker) is skipped and reported (negative control)" || bad "a live tree (a .running marker) is skipped and reported (negative control)"
  [[ "$out" == *'skip .worktrees/ahead: branch lane/ahead has not landed on main'* && "$out" == *"skip $L/c-ahead: branch lane/c-ahead has not landed on main"* ]] \
    && ok "an unlanded lane is skipped and reported, from each legacy root (negative control)" || bad "an unlanded lane is skipped and reported, from each legacy root (negative control)"
  [[ "$out" == *"skip $L/taken: destination $s/taken exists"* && -f "$s/taken/f.txt" ]] && listed "$r/$L/taken" \
    && ok "a lane whose destination exists is skipped and the destination kept" || bad "a lane whose destination exists is skipped and the destination kept"
  [[ "$out" == *'left in place: .worktrees/handmade (not a registered worktree)'* && "$out" == *"left in place: $L/host (not a registered worktree)"* ]] \
    && ok "unregistered folders under each legacy root are left in place and listed" || bad "unregistered folders under each legacy root are left in place and listed"
  [[ "$out" != *'left in place: .worktrees/dirty'* && "$out" != *'left in place: .worktrees/live/'* ]] \
    && ok "a registered worktree and the folders inside one are not listed as left in place" || bad "a registered worktree and the folders inside one are not listed as left in place"
  [[ -f "$r/.sdlc/archive/stray-notes.txt" ]] && ok "tickets.py tidy moved the loose .sdlc file into archive/" || bad "tickets.py tidy moved the loose .sdlc file into archive/"
  [[ -d "$r/.worktrees" && "$out" == *'kept .worktrees/'* && -d "$r/$L" ]] \
    && ok "the legacy roots are kept while they are not empty" || bad "the legacy roots are kept while they are not empty"

  snap1=$(state)
  out=$(cd "$r" && bash "$me" --apply 2>&1); rc=$?
  snap2=$(state)
  [[ $rc -eq 0 && "$snap1" == "$snap2" && "$out" != *'move '* && "$out" == *'nothing to move' ]] \
    && ok "a second apply moves nothing, changes nothing and says nothing to move (idempotent)" || bad "a second apply moves nothing, changes nothing and says nothing to move (idempotent): $out"

  rm "$r/.worktrees/dirty/untracked.txt" "$r/.worktrees/live/.sdlc/runtime/tasks/x/builder-L1.running"
  rm -r "$r/.worktrees/handmade" "$r/$L/host" "$s/taken"
  g worktree unlock "$r/$L/c-locked"
  g add -A && g commit -q -m tidy  # the tidy move, so the non-fast-forward merge below has a clean index
  g merge -q --no-edit lane/ahead; g merge -q --no-edit lane/c-ahead
  out=$(cd "$r" && bash "$me" --apply 2>&1); rc=$?
  [[ $rc -eq 0 && ! -e "$r/.worktrees" && $(git -C "$r" worktree list --porcelain | grep -c "^worktree $s/") -eq 9 ]] \
    && ok "with the blockers gone every SDLC tree moves and the empty .worktrees/ is removed" || bad "with the blockers gone every SDLC tree moves and the empty .worktrees/ is removed: $out"
  [[ -d "$r/$L" ]] && listed "$r/$L/agent-x" && [[ ! -e "$r/$L/tmp" ]] \
    && ok "$L/ keeps Claude's agent-x tree and loses its emptied tmp/" || bad "$L/ keeps Claude's agent-x tree and loses its emptied tmp/"
  out=$(cd "$r" && bash "$me" 2>&1)
  [[ "$out" == "skip $L/agent-x: Claude Code's own worktree"$'\n''nothing to move' ]] \
    && ok "a dry run of a migrated repo says nothing to move: $(tr '\n' '|' <<<"$out")" || bad "a dry run of a migrated repo says nothing to move: $out"
  out=$(cd "$r" && bash "$here/migrate-0.23.sh" 2>&1)
  [[ "$out" == *'nothing to move' ]] && ok "migrate-0.23.sh runs this script" || bad "migrate-0.23.sh runs this script: $out"

  # T-0561: a bare clone with a lane beside it reports the root and exits 0, from the lane and from the bare dir
  git clone -q --bare "$r" "$t/kit/.bare" && git -C "$t/kit/.bare" worktree add -q --detach "$t/kit/lanes/a" HEAD >/dev/null 2>&1
  snap1=$(git -C "$t/kit/.bare" worktree list --porcelain; find "$t/kit" -maxdepth 3 | sort)
  out=$(cd "$t/kit/lanes/a" && bash "$me" 2>&1); rc=$?
  [[ $rc -eq 0 && "$out" == *"bare clone: worktree root $t/kit/lanes"* && "$out" == *'nothing to move'* ]] \
    && ok "bare clone: from a lane it prints the root and nothing to move, exit 0" || bad "bare clone: from a lane it prints the root and nothing to move, exit 0: rc $rc $out"
  out=$(cd "$t/kit/.bare" && bash "$me" --apply 2>&1); rc=$?
  snap2=$(git -C "$t/kit/.bare" worktree list --porcelain; find "$t/kit" -maxdepth 3 | sort)
  [[ $rc -eq 0 && "$out" == *"bare clone: worktree root $t/kit/lanes"* && "$snap1" == "$snap2" ]] \
    && ok "bare clone: from the bare dir --apply prints the root and changes nothing" || bad "bare clone: from the bare dir --apply prints the root and changes nothing: rc $rc $out"
  # T-0569: the primary checkout sits on `candidate`; a lane landed on main but not on candidate still moves
  local r2="$t/repo2"
  g2() { git -C "$r2" -c user.name=t -c user.email=t@t "$@" >/dev/null 2>&1; }
  mkdir -p "$r2" && git -C "$r2" init -q -b main && g2 commit -q --allow-empty -m init
  g2 checkout -q -b candidate
  g2 worktree add -q -b lane/landed "$r2/.worktrees/landed" main
  g2 config core.excludesFile "$r/.gitignore"
  rec "$r2/.worktrees/landed"
  echo new >"$r2/.worktrees/landed/l.txt" && g2 -C "$r2/.worktrees/landed" add l.txt && g2 -C "$r2/.worktrees/landed" commit -q -m "lane work"
  g2 update-ref refs/heads/main "$(git -C "$r2/.worktrees/landed" rev-parse HEAD)"
  out=$(cd "$r2" && bash "$me" --apply 2>&1); rc=$?
  [[ $rc -eq 0 && "$out" != *'has not landed'* ]] && git -C "$r2" worktree list --porcelain | grep -qxF "worktree $t/repo2.wt/landed" \
    && ok "primary checkout on candidate: a lane landed on main moves instead of being skipped" \
    || bad "primary checkout on candidate: a lane landed on main moves instead of being skipped: rc $rc $out"
  # T-1254: the legacy sibling <name>.worktrees: only managed idle trees move, records follow a successful move only
  local r3="$t/repo3" o3="$t/repo3.worktrees" s3="$t/repo3.wt" busy real
  g3() { git -C "$r3" -c user.name=t -c user.email=t@t "$@" >/dev/null 2>&1; }
  on3() { git -C "$r3" worktree list --porcelain | grep -qxF "worktree $1"; }
  state3() {
    git -C "$r3" worktree list --porcelain; git -C "$r3" for-each-ref
    find "$o3" "$s3" 2>/dev/null | sort
    find "$o3" "$s3" -name .lane.json -exec cat {} + 2>/dev/null
  }
  mkdir -p "$r3" && git -C "$r3" init -q -b main && g3 commit -q --allow-empty -m init
  g3 config core.excludesFile "$r/.gitignore"
  for name in idle busy collide linked fails; do g3 worktree add -q -b "lane/$name" "$o3/$name"; rec "$o3/$name"; done
  g3 worktree add -q -b by-hand "$o3/by-hand"
  g3 worktree add -q --detach "$t/missing" && rm -rf "$t/missing"
  git clone -q "$r3" "$o3/unrelated" 2>/dev/null; mkdir -p "$o3/unrelated/empty"
  mkdir -p "$s3/collide" && echo mine >"$s3/collide/f.txt" && ln -s "$t/nowhere" "$s3/linked"
  (cd "$o3/busy" && exec sleep 300) &
  busy=$!
  real=$(command -v git)
  mkdir -p "$t/bin" && printf '#!/bin/sh\ncase "$*" in "worktree move "*/fails" "*) exit 1;; esac\nexec "%s" "$@"\n' "$real" >"$t/bin/git" && chmod +x "$t/bin/git"
  snap1=$(state3); out=$(cd "$r3" && bash "$me" 2>&1); snap2=$(state3)
  [[ "$snap1" == "$snap2" && "$out" == *"would move ../repo3.worktrees/idle -> $s3/idle"* ]] \
    && ok "legacy sibling: the preview plans the idle managed lane and changes nothing" || bad "legacy sibling: the preview plans the idle managed lane and changes nothing: $out"
  out=$(cd "$r3" && PATH="$t/bin:$PATH" bash "$me" --apply 2>&1); rc=$?
  [[ $rc -eq 0 ]] && on3 "$s3/idle" && [[ ! -e "$o3/idle" ]] && grep -qF "\"path\": \"$s3/idle\"" "$s3/idle/.lane.json" \
    && ok "legacy sibling: the lane moves and its .lane.json names the new path" || bad "legacy sibling: the lane moves and its .lane.json names the new path: rc $rc $out"
  [[ "$out" == *"skip ../repo3.worktrees/busy: in use by pid $busy"* ]] && on3 "$o3/busy" \
    && ok "legacy sibling: an active tree is skipped (negative control)" || bad "legacy sibling: an active tree is skipped (negative control): $out"
  [[ "$out" == *"skip ../repo3.worktrees/collide: destination $s3/collide exists"* && "$out" == *"skip ../repo3.worktrees/linked: destination $s3/linked exists"* \
     && "$(cat "$s3/collide/f.txt")" == mine ]] && on3 "$o3/collide" && on3 "$o3/linked" \
    && ok "legacy sibling: a collision, a dangling symlink too, keeps both sides" || bad "legacy sibling: a collision, a dangling symlink too, keeps both sides: $out"
  [[ "$out" == *'skip ../repo3.worktrees/by-hand: not managed by SDLC (no .lane.json)'* && -d "$o3/unrelated/empty" \
     && "$out" == *'left in place: ../repo3.worktrees/unrelated (not a registered worktree)'* ]] && on3 "$o3/by-hand" \
    && ok "legacy sibling: a manual tree and an unrelated clone stay (negative control)" || bad "legacy sibling: a manual tree and an unrelated clone stay (negative control): $out"
  [[ "$out" == *'skip ../repo3.worktrees/fails: git worktree move failed'* ]] && on3 "$o3/fails" && grep -qF "\"path\": \"$o3/fails\"" "$o3/fails/.lane.json" \
    && ok "legacy sibling: a failed move leaves the tree and its record as they were" || bad "legacy sibling: a failed move leaves the tree and its record as they were: $out"
  if on3 "$t/missing"; then ok "no global prune: the registration of another missing tree stays"; else bad "no global prune: the registration of another missing tree stays"; fi
  snap1=$(state3); out=$(cd "$r3" && PATH="$t/bin:$PATH" bash "$me" --apply 2>&1); snap2=$(state3)
  [[ "$snap1" == "$snap2" && "$out" != *"move ../repo3.worktrees/idle"* ]] && ok "legacy sibling: a second apply changes nothing" || bad "legacy sibling: a second apply changes nothing: $out"
  { kill "$busy" && wait "$busy"; } 2>/dev/null
  # negative control: without the ownership test the manual tree would move
  cp -R "$here" "$t/mut" && sed '/# MANAGED-ONLY$/d' "$me" >"$t/mut/migrate-worktrees.sh"
  out=$(cd "$r3" && bash "$t/mut/migrate-worktrees.sh" 2>&1)
  [[ "$out" == *'would move ../repo3.worktrees/by-hand'* ]] \
    && ok "mutant MANAGED-ONLY: without the ownership test the manual tree would move" || bad "mutant MANAGED-ONLY: without the ownership test the manual tree would move: $out"
  selftest_destinations
  if (( fails )); then echo "migrate-worktrees.sh selftest: FAIL ($fails)"; return 1; fi
  echo "migrate-worktrees.sh selftest: ok"
}

# selftest_destinations: ownership, the configured root and redirected parents (T-1279), in selftest's folder $t
# shellcheck disable=SC2034  # is() reads the variables through eval
selftest_destinations() {
  local d r o out snap mut="$t/mut2" script="" man=tmp/notes-2147483646/w
  repo() {  # repo <name>: a repository $r in its own folder $d, its legacy sibling $o and an empty $d/sibling
    d="$t/$1"; r="$d/repo"; o="$d/repo.worktrees"
    mkdir -p "$d/sibling" && git init -q -b main "$r" && printf '.sdlc/\n.lane.json\n.owner.json\n' >"$r/.gitignore"
    git -C "$r" add -A && git -C "$r" commit -q -m init
  }
  tree() {  # tree <rel>: a worktree under the legacy sibling, with a lane record unless it is a role's
    git -C "$r" worktree add -q -b "lane/${1//\//-}" "$o/$1"
    [[ "$1" == tmp/* ]] || printf '{"lane": "%s", "branch": "lane/%s", "kind": "fanout", "path": "%s"}\n' "${1##*/}" "${1//\//-}" "$o/$1" >"$o/$1/.lane.json"
  }
  marked() { python3 "$here/wtroot.py" mark "$o/tmp/$1" --pid "$(bash -c 'echo $$')" --role builder-L1; }  # marked <name>: a dead owner
  picker() {  # the merged idle lane inner/picker, made by lanes.py open as a project does
    (cd "$r" && python3 "$here/lanes.py" open picker --agent codex --path ../repo.worktrees/inner/picker) >/dev/null
    git -C "$r" worktree unlock "$o/inner/picker"
    echo x >"$o/inner/picker/f" && git -C "$o/inner/picker" add f && git -C "$o/inner/picker" commit -q -m work
    git -C "$r" merge -q --no-ff -m merge codex/picker
  }
  run() { (cd "$r" && bash "${script:-$me}" "$@" 2>&1); }
  at_() { git -C "$r" worktree list --porcelain | grep -qxF "worktree $1"; }
  all() {  # everything a refused move must leave alone
    git -C "$r" worktree list --porcelain; git -C "$r" for-each-ref; (cd "$d" && find . -path ./repo/.git -prune -o -print | sort)
    find "$d" \( -name .lane.json -o -name .owner.json \) -exec cat {} +
  }
  is() { if eval "$2"; then ok "$1"; else bad "$1: $out"; fi; }  # is <label> <test>
  mutant() { rm -rf "$mut"; cp -R "$here" "$mut"; sed "$2" "$here/$1" >"$mut/$1"; script="$mut/migrate-worktrees.sh"; }  # mutant <file> <sed>
  fakegit() {  # fakegit <case pattern of the arguments> <command>: a git in $d/bin that runs the command first
    mkdir -p "$d/bin"
    printf '#!/bin/sh\ncase "$*" in %s) %s;; esac\nexec "%s" "$@"\n' "$1" "$2" "$real" >"$d/bin/git" && chmod +x "$d/bin/git"
  }

  # who made it: a manual tree under a role's folder name, malformed records, and trees SDLC did make
  repo owned
  tree $man; tree tmp/notes-2147483645/w; tree tmp/T-1-builder/w; tree empty; tree valid; tree old; marked T-1-builder
  echo '{}' >"$o/tmp/notes-2147483645/.owner.json"; echo '{}' >"$o/empty/.lane.json"
  echo '{"lane": "old", "branch": "lane/old", "kind": "solo"}' >"$o/old/.lane.json"  # before T-1254 a record named no path
  snap=$(all); out=$(run)
  is "ownership: the preview keeps a manual tree in a role-shaped folder and malformed records, says why and changes nothing" \
    '[[ "$snap" == "$(all)" && "$out" == *"skip ../repo.worktrees/$man: not managed by SDLC (no .lane.json and no tmp/notes-2147483646/.owner.json)"* \
      && "$out" == *"skip ../repo.worktrees/tmp/notes-2147483645/w: tmp/notes-2147483645/.owner.json is not an owner record"* \
      && "$out" == *"skip ../repo.worktrees/empty: its .lane.json is not a lane record"* && $(grep -c "^would move" <<<"$out") -eq 3 ]]'
  mutant migrate-worktrees.sh '/# MANAGED-ONLY$/d'; out=$(run); script=""
  is "mutant MANAGED-ONLY: without the ownership check the manual and malformed trees would move" \
    '[[ "$out" == *"would move ../repo.worktrees/$man "* && "$out" == *"would move ../repo.worktrees/tmp/notes-2147483645/w "* && "$out" == *"would move ../repo.worktrees/empty "* ]]'
  out=$(run --apply)
  is "ownership: apply keeps the same three where they are and moves each valid tree once" \
    'at_ "$o/$man" && at_ "$o/tmp/notes-2147483645/w" && at_ "$o/empty" && at_ "$d/repo.wt/valid" && at_ "$d/repo.wt/old" \
      && at_ "$d/repo.wt/tmp/T-1-builder/w" && [[ $(grep -c "^move" <<<"$out") -eq 3 && $(grep -c "^skip" <<<"$out") -eq 3 ]]'
  snap=$(all); out=$(run --apply)
  is "ownership: a second apply changes nothing" '[[ "$snap" == "$(all)" && "$out" == *"nothing to move" ]]'

  # the configured root: preview, apply, wtroot.py dest and lanes.py probe name one folder, inner/picker kept
  repo conf; picker; tree tmp/T-1-builder/w; marked T-1-builder
  mkdir "$r/.sdlc" && echo 'lanes_root: ../special' >"$r/.sdlc/config"
  local probed dest="$d/special/inner/picker"
  probed=$(cd "$r" && python3 "$here/lanes.py" probe other --agent codex | sed -n 's/^path: //p')
  mutant wtroot.py 's/else lanes_root(cwd)  # LANES-ROOT/else root(cwd)/'; out=$(run); script=""
  is "mutant LANES-ROOT: without the override the lane would go to repo.wt" '[[ "$out" == *"would move ../repo.worktrees/inner/picker -> $d/repo.wt/inner/picker"* ]]'
  out=$(run)
  is "configured root: the preview, wtroot.py dest and lanes.py probe agree on ../special; a role tree stays under wtroot.py root" \
    '[[ "$out" == *"would move ../repo.worktrees/inner/picker -> $dest"* && "$probed" == "$d/special/other" && ! -e "$d/special" \
      && "$(python3 "$here/wtroot.py" dest inner/picker --cwd "$r")" == "$dest" && "$out" == *"-> $d/repo.wt/tmp/T-1-builder/w"* ]]'
  out=$(run --apply)
  is "configured root: apply moves the lane there and its record names the place" \
    'at_ "$dest" && at_ "$d/repo.wt/tmp/T-1-builder/w" && grep -qF "\"path\": \"$dest\"" "$dest/.lane.json" && [[ ! -e "$o" ]]'

  repo home; tree a; tree tmp/T-1-builder/w; marked T-1-builder  # role trees stay in the legacy sibling, lanes leave it
  mkdir "$r/.sdlc" && printf 'worktree_root: ../repo.worktrees\nlanes_root: ../special\n' >"$r/.sdlc/config"
  out=$(run)
  is "configured root: a role tree already under its configured root is not listed, the lane beside it moves" \
    '[[ "$out" == *"would move ../repo.worktrees/a -> $d/special/a"* && "$out" != *T-1-builder* ]]'

  # a parent of the destination that is a symlink, swapped in after the preview
  repo link; picker
  mkdir -p "$d/repo.wt/inner"; out=$(run)
  is "redirect: with plain parents the preview plans the move" '[[ "$out" == *"would move ../repo.worktrees/inner/picker -> $d/repo.wt/inner/picker"* ]]'
  rmdir "$d/repo.wt/inner" && ln -s "$d/sibling" "$d/repo.wt/inner"
  snap=$(all); out=$(run --apply)
  is "redirect: a parent swapped for a symlink after the preview keeps the lane; sibling, refs, registrations and records stay" \
    '[[ "$snap" == "$(all)" && -z "$(ls -A "$d/sibling")" && "$out" == *"skip ../repo.worktrees/inner/picker: destination "*"/repo.wt/inner is a symlink to $d/sibling"* ]]'
  out=$(run); is "redirect: the next preview says so too" '[[ "$out" == *"skip ../repo.worktrees/inner/picker: destination "*" is a symlink to $d/sibling"* ]]'
  mutant lane_opening.py 's/^    why = .*  # MOVE-PARENTS/    why = None/'; out=$(run --apply); script=""
  is "mutant MOVE-PARENTS: without the parent check the lane lands in the sibling" 'at_ "$d/sibling/picker"'

  # the state changes during the apply: the plan holds both trees, and moving the first one breaks the second
  local real kind does
  real=$(command -v git)
  for kind in none link record mutant; do
    repo "race-$kind"; tree a; tree inner/b; mkdir -p "$d/repo.wt"
    case $kind in
      none) does=: ;;
      record) does="echo '{}' >'$o/inner/b/.lane.json'" ;;
      *) does="ln -s '$d/sibling' '$d/repo.wt/inner'" ;;
    esac
    fakegit '"worktree move "*/a" "*' "$does"
    [[ $kind != mutant ]] || mutant migrate-worktrees.sh 's/ || {.*}  # CHECK-AGAIN$//'
    out=$(PATH="$d/bin:$PATH" run --apply); script=""
    case $kind in
      none) is "during apply: nothing changed, so both trees move (control)" 'at_ "$d/repo.wt/a" && at_ "$d/repo.wt/inner/b"' ;;
      mutant) is "mutant CHECK-AGAIN: without the second check the tree follows the symlink" 'at_ "$d/sibling/b"' ;;
      *) is "during apply: a $kind changed after the plan keeps the second tree" \
        'at_ "$d/repo.wt/a" && at_ "$o/inner/b" && [[ -z "$(ls -A "$d/sibling")" && "$out" == *"skip ../repo.worktrees/inner/b: "* ]]' ;;
    esac
  done

  # two legacy roots with the same relative path, and a refused git worktree move
  repo twice; tree x; git -C "$r" worktree add -q -b other "$r/.worktrees/x"
  echo '{"lane": "x", "branch": "other", "kind": "solo"}' >"$r/.worktrees/x/.lane.json"
  out=$(run)
  is "one destination, two trees: the preview plans the first and says why the second stays" \
    '[[ $(grep -c "^would move" <<<"$out") -eq 1 && "$out" == *": destination $d/repo.wt/x is planned for another tree"* ]]'
  mutant migrate-worktrees.sh '/# ONE-EACH$/d'; out=$(run); script=""
  is "mutant ONE-EACH: without the check the preview promises one folder twice" '[[ $(grep -c "^would move" <<<"$out") -eq 2 ]]'
  repo refused; tree deep/er/x; fakegit '"worktree move "*' 'exit 1'
  out=$(PATH="$d/bin:$PATH" run --apply)
  is "a refused git worktree move leaves none of the folders made for it" 'at_ "$o/deep/er/x" && [[ "$out" == *"git worktree move failed"* && ! -e "$d/repo.wt" ]]'
}

case "${1:-}" in
  --selftest) selftest ;;
  ""|--apply) migrate "${1:-}" ;;
  *) echo "usage: migrate-worktrees.sh [--apply | --selftest]" >&2; exit 2 ;;
esac

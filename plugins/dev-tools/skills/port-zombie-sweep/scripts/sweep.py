#!/usr/bin/env python3
"""List dev servers holding TCP LISTEN ports and rank likely zombies. Read-only, kills nothing.

Usage: sweep.py [--all] [--each | --kill-list | --snapshot] [--min-port N]
       sweep.py --recheck FILE --pid N [--pid N ...]
  --kill-list  print only the suggested PIDs, space separated (discovery, not approval)
  --each       one row per process instead of groups
  --all        include non-dev processes (system daemons, apps)
  --min-port   ignore ports below N (default 1024)
  --snapshot   print every row with its identity as JSON, for a later --recheck
  --recheck    compare the --pid rows of a snapshot with the processes now: stdout has the
               unchanged, still eligible PIDs, stderr a skip line for each other one; exit 1 on a skip
"""
import argparse, json, os, re, subprocess, sys
from collections import defaultdict

DEV = re.compile(r"\b(node|bun|deno|vite|next|webpack|esbuild|astro|nuxt|remix|storybook|"
                 r"python\d*(\.\d+)?|uvicorn|gunicorn|flask|ruby|rails|puma|php|java|hugo|"
                 r"jekyll|wrangler|workerd|http-server|serve)\b", re.I)

# What makes a process the one that was approved. The running time is left out: it always changes.
IDENTITY = ("start", "uid", "ppid", "args", "cwd", "cwd_gone", "ports")

def run(cmd):  # fixed locale and zone, so two readings of one start time are the same text
    return subprocess.run(cmd, capture_output=True, text=True,
                          env=dict(os.environ, LC_ALL="C", TZ="UTC")).stdout

def days(etime):  # [[dd-]hh:]mm:ss -> float days
    d, _, rest = etime.rpartition("-")
    parts = [int(x) for x in rest.split(":")]
    while len(parts) < 3: parts.insert(0, 0)
    h, m, s = parts
    return int(d or 0) + (h * 3600 + m * 60 + s) / 86400

def ambiguous(wd):  # a LaunchAgent or system service also has ppid 1; its cwd is / or unreadable
    return wd in ("/", "?")

def eligible(why, wd):
    """The one rule for what may be suggested, shared by every output and by --recheck."""
    return ("orphan" in why or "cwd-gone" in why) and not ambiguous(wd)

def skip_reason(old, new):
    """Why a selected row must be left alone, or None when it is unchanged and eligible."""
    if old is None: return "not in the snapshot"
    if new is None: return "no longer listening, or no longer a dev process"
    unknown = [f for f in IDENTITY if old.get(f) in (None, "") or new.get(f) in (None, "")]
    if unknown: return "unverifiable: no " + ", ".join(unknown)
    changed = [f for f in IDENTITY if old[f] != new[f]]
    if changed: return "changed: " + ", ".join(changed)
    if not new["eligible"]: return "review-only or live, never swept"
    return None

ap = argparse.ArgumentParser()
ap.add_argument("--all", action="store_true")
ap.add_argument("--kill-list", action="store_true")
ap.add_argument("--each", action="store_true")
ap.add_argument("--min-port", type=int, default=1024)
ap.add_argument("--snapshot", action="store_true")
ap.add_argument("--recheck", metavar="FILE")
ap.add_argument("--pid", action="append", default=[])
a = ap.parse_args()
if bool(a.recheck) != bool(a.pid):
    ap.error("--recheck FILE and at least one --pid go together")
if a.recheck:
    try:
        with open(a.recheck) as f: snap = json.load(f)
        approved = {str(r["pid"]): r for r in snap["processes"]}
        a.min_port = int(snap["min_port"])  # compare the same range of ports
    except (OSError, ValueError, KeyError, TypeError) as e:
        ap.error(f"cannot read the snapshot {a.recheck}: {e!r}")
identify = bool(a.snapshot or a.recheck)

ports, pid = defaultdict(set), None
for line in run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-Fpn"]).splitlines():
    if line[0] == "p": pid = line[1:]
    elif line[0] == "n":
        p = int(line.rsplit(":", 1)[1])
        if p >= a.min_port: ports[pid].add(p)
if not ports and not a.recheck:
    raise SystemExit("no listening ports")

info, ident, cwd, pid = {}, {}, {}, None
if ports:
    # lstart is five words (day name, month, day, time, year), so it needs its own split width.
    cols, width = ("pid=,ppid=,etime=,uid=,lstart=,args=", 10) if identify else ("pid=,ppid=,etime=,args=", 4)
    for line in run(["ps", "-ww", "-o", cols, "-p", ",".join(ports)]).splitlines():
        f = line.split(None, width - 1)
        if len(f) != width: continue
        info[f[0]] = (f[1], f[2], f[-1])
        if identify: ident[f[0]] = {"uid": f[3], "start": " ".join(f[4:9])}
    for line in run(["lsof", "-a", "-d", "cwd", "-Fn", "-p", ",".join(ports)]).splitlines():
        if line[0] == "p": pid = line[1:]
        elif line[0] == "n":
            # Linux lsof can put a readlink error in the name field instead of a path.
            if line.startswith("n/") and " (readlink:" not in line:
                cwd[pid] = line[1:]

rows = []
for pid, ps in ports.items():
    if pid not in info: continue
    ppid, etime, args = info[pid]
    exe = os.path.basename(args.split()[0])
    dev = bool(DEV.search(exe) or DEV.search(args[:200]))
    if not dev and not a.all: continue
    d, wd, why = days(etime), cwd.get(pid, "?"), []
    if dev:
        if ppid == "1": why.append("orphan")
        if not ambiguous(wd) and not os.path.isdir(wd): why.append("cwd-gone")
        if why and ambiguous(wd): why.append("review-only")
        if d >= 1: why.append(f"{d:.0f}d-old")
    score = 3 * ("orphan" in why) + 3 * ("cwd-gone" in why) + min(d, 7) / 7
    rows.append((score, pid, ppid, d, sorted(ps), args, wd, why, exe))

rows.sort(key=lambda r: -r[0])
suggested = [r[1] for r in rows if eligible(r[7], r[6])]

if identify:
    now = {pid: dict(ident[pid], pid=pid, ppid=ppid, args=args, ports=ps, tags=why,
                     cwd=None if wd == "?" else wd, cwd_gone="cwd-gone" in why,
                     eligible=pid in suggested)
           for score, pid, ppid, d, ps, args, wd, why, exe in rows}
    if a.snapshot:
        print(json.dumps({"min_port": a.min_port, "processes": list(now.values())}, indent=1))
        raise SystemExit
    skipped = 0
    for pid in dict.fromkeys(a.pid):  # only what was selected: nothing new can join
        reason = skip_reason(approved.get(pid), now.get(pid))
        if reason:
            skipped = 1
            print(f"skip {pid}: {reason}", file=sys.stderr)
        else:
            print(pid)
    raise SystemExit(skipped)

if a.kill_list:
    print(" ".join(suggested)); raise SystemExit
if a.each:
    for score, pid, ppid, d, ps, args, wd, why, exe in rows:
        pl = ",".join(map(str, ps[:4])) + (f" +{len(ps)-4}" if len(ps) > 4 else "")
        print(f"{pid:>6}  ppid {ppid:>6}  {d:5.1f}d  ports {pl:<22} {','.join(why) or '-':<22} {wd}")
        print(f"        {args[:140]}")
else:
    groups = defaultdict(list)
    for r in rows:
        tags = tuple(t for t in r[7] if not t.endswith("d-old"))
        groups[(r[6], r[8], tags)].append(r)
    for (wd, exe, tags), g in sorted(groups.items(), key=lambda kv: -max(r[0] for r in kv[1])):
        ps = sorted(p for r in g for p in r[4])
        pl = ",".join(map(str, ps[:3])) + (f" +{len(ps)-3}" if len(ps) > 3 else "")
        oldest = max(r[3] for r in g)
        print(f"{len(g):>4}x {exe:<12} {','.join(tags) or 'live':<16} oldest {oldest:4.1f}d  ports {pl:<20} {wd}")
        if eligible(tags, wd):
            print(f"      suggested pids {' '.join(r[1] for r in g[:12])}{' ...' if len(g) > 12 else ''}")

print(f"\n{len(rows)} dev processes. Suggested (orphan or cwd-gone): {len(suggested)}")
print("All suggested PIDs: sweep.py --kill-list. Recheck a selection before acting: sweep.py --recheck")

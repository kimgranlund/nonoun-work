#!/usr/bin/env python3
"""lanes.py: the command. It reads the arguments and passes on every name of the lane_*.py modules, which hold the working code by area (T-1305).

Each module imports only the ones before it in MODULES. The help text below is put together from their parts."""
import argparse, json, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tickets  # same scripts/ dir: the only front matter parser
import plugin_min  # same scripts/ dir: the repo's minimum plugin version (T-0593)
import shards  # same scripts/ dir: the selftest cases as check.sh shard jobs (T-0860)
# all of them here and none inside a function: a landing replaces these files while it runs. lane_landing is last: gate_receipt.py, which it
# imports, puts its own folder first in the path, and a copy of lanes.py elsewhere needs the modules beside it
import lane_shared, lane_claims, lane_ready, lane_closing, lane_opening, lane_view, lane_landing
from lane_shared import *
from lane_claims import *
from lane_ready import *
from lane_closing import *
from lane_opening import *
from lane_view import *
from lane_landing import *

MODULES = (lane_shared, lane_claims, lane_ready, lane_closing, lane_opening, lane_view, lane_landing)
USAGE = {k: text for m in MODULES for k, text in m.USAGE.items()}
HELP = {k: text for m in MODULES for k, text in m.HELP.items()}
__doc__ = """lanes.py: the one home of the lane lifecycle. Probe, open, close, finish, ready, sweep, list, status, check, port and archive a lane.

""" + ''.join(USAGE[k] for k in (
    'probe', 'open', 'close', 'finish', 'ready', 'sweep', 'list', 'status', 'claim', 'claims', 'owners', 'who', 'check', 'port', 'archive', 'orphans')) + """\
  lanes.py selftest [--shard i/n | --case NAME ...] [--list]

Design: docs/specs/sdlc/lane-lifecycle.md (section 17 wins over sections 1 to 16). Python API for callers:
open_lane, close_lane, finish, sweep, list_lanes, lane_status, claim_paths, release_claims, owners, still_open(root, ticket), landed, patch_landed, landed_and_gone, config, host_record. open_lane and close_lane
return a dict with rc, message, lane, path and branch; sweep returns (list of those dicts, rc); finish returns the exit code
and prints through its say= callable. open_lane takes
keyword-only path= (the tree; the leaf is its basename), branch= (used verbatim) and check_claim=False (skip the claim
rule for local ids; the ids are still recorded); the CLI spells them --path, --branch and --no-claim.
host_record(name, branch, into, tickets, base=None, cwd='.') writes <lanes root>/host/<name>.lane.json with every
record field (kind host), overwriting a record of that name, and returns it.
""" + ''.join(HELP[k] for k in (
    'Kinds', 'Landed test', 'Truth table', 'Sweep', 'Close steps', 'Finish', 'Ready', 'Open', 'Record fields', 'Write areas', 'Config'))


def add_claim_parsers(sub):
    p = sub.add_parser('claim', help='record the paths a lane will create or change (T-0874)')
    p.add_argument('lane')
    p.add_argument('globs', nargs='*', metavar='GLOB')
    p.add_argument('--append', action='store_true', help='a shared append-only path: other append claims warn, not refuse')
    p.add_argument('--release', action='store_true', help="drop the lane's claims (all, or the globs given)")
    p = sub.add_parser('owners')
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('claims', help='check the lane against the other lanes\' path claims (T-0875)')
    p.add_argument('ccmd', choices=['check'])
    p.add_argument('--staged', action='store_true', help='the staged paths (a pre-commit hook), not the whole lane diff')


def main(argv=None):
    ap = argparse.ArgumentParser(prog='lanes.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', metavar='{open,probe,close,finish,ready,sweep,list,status,who,check,port,archive,orphans,claim,claims,owners,selftest}')
    sub.required = True
    p = sub.add_parser('open')
    p.add_argument('name')
    p.add_argument('--agent', choices=AGENTS, help='the host this work belongs to; with no ticket it opens a standalone lane on <agent>/<name> (T-1254)')
    p.add_argument('--base')
    p.add_argument('--into')
    p.add_argument('--ticket', action='append', default=[])
    p.add_argument('--tickets', action='append', default=[], metavar='ID,ID',
                   help='comma-separated ticket ids, merged after any --ticket in order, duplicates dropped (T-0691)')
    p.add_argument('--kind', choices=KINDS, help='default: standalone with --agent and no ticket, else fanout')
    p.add_argument('--title')
    p.add_argument('--root')
    p.add_argument('--path')
    p.add_argument('--branch')
    p.add_argument('--no-claim', action='store_true')
    p.add_argument('--claim', action='store_true', help='claim each local ticket (tickets.py claim) and commit the claim in main first (T-0800)')
    p.add_argument('--by', metavar='AGENT', help='with --claim: the claimant (default: tickets.py claim\'s, $SDLC_HOST or the host)')
    p.add_argument('--dry-run', action='store_true')
    p = sub.add_parser('probe')
    p.add_argument('name')
    p.add_argument('--agent', choices=AGENTS)
    p.add_argument('--ticket', action='append', default=[])
    p.add_argument('--kind', choices=KINDS, help='default: solo with --ticket, else standalone')
    for f in ('--base', '--into', '--path', '--branch'):
        p.add_argument(f)
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('close')
    p.add_argument('target')
    p.add_argument('--into')
    p.add_argument('--discard', action='store_true')
    p.add_argument('--force', action='store_true', help='remove the lane although an ignored file or a process in it would stop the close (T-1262)')
    p.add_argument('--dry-run', action='store_true')
    p = sub.add_parser('finish')
    p.add_argument('target')
    p.add_argument('--private-notes', action='store_true', help='keep verifier notes only in ignored run records, including on a retry')
    p.add_argument('--backup', metavar='REMOTE/REF')
    p.add_argument('--transcript', metavar='JSONL')
    p.add_argument('--verifier-transcript', metavar='JSONL')
    p.add_argument('--verifier-agent-id', metavar='ID', help='record the verifier from its sub-agent transcript and prune it (T-0800)')
    p.add_argument('--solo-agent-id', metavar='ID', help='record the solo from its sub-agent transcript and prune it (T-0800)')
    p.add_argument('--no-ticket', action='store_true', help='land a lane with no ticket behind the land gate, no verdict and no close (T-0821)')
    p.add_argument('--allow-root', action='store_true', help='with --no-ticket, land new or changed host-loaded root files (.mcp.json, .claude/**, AGENTS.md ...) on purpose (T-0942)')
    p.add_argument('--force', action='store_true', help='close the lane although an ignored file or a process in it would stop it (T-1262)')
    p.add_argument('--approved', metavar='"WHO: WHY"', help='land the loosened checks finish listed with write_areas: on (T-1297), or a change main\'s own checks refused with gate_files: (T-1298): who approved it, and why')
    p = sub.add_parser('ready')
    p.add_argument('target', nargs='?')
    p.add_argument('--ticket')
    p.add_argument('--notify-cmd', metavar='CMD', help='shell command run in the main checkout after the pin, with SDLC_READY_TICKET, SDLC_READY_SHA, SDLC_READY_PATH')
    p = sub.add_parser('sweep')
    p.add_argument('--apply', action='store_true')
    p.add_argument('--delete-branches', action='store_true', help='with --apply, also delete the local branch of each removed tree, after its archive ref (T-1254)')
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('list')
    p.add_argument('--all', action='store_true')
    p.add_argument('--ready', action='store_true')
    p.add_argument('--stale', action='store_true')
    p.add_argument('--fail', action='store_true')
    p.add_argument('--json', action='store_true')
    p.add_argument('--overlap', nargs='+', metavar='PATH', help='each open lane whose diff from its base touches a path (T-0821)')
    p.add_argument('--together', nargs='+', metavar='TICKET', help='which of these tickets can run at the same time (T-1390)')
    p = sub.add_parser('status')
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('who')
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('check')
    p.add_argument('--warn', action='store_true')
    p = sub.add_parser('port')
    p.add_argument('path', nargs='?')
    p = sub.add_parser('archive')
    asub = p.add_subparsers(dest='acmd', metavar='{list,restore}')
    asub.required = True
    q = asub.add_parser('list')
    q.add_argument('branch', nargs='?')
    q = asub.add_parser('restore')
    q.add_argument('spec', metavar='<date>/<branch>')
    sub.add_parser('orphans')
    add_claim_parsers(sub)  # T-0874: claim and owners; T-0875: claims check
    st = sub.add_parser('selftest')
    pick = st.add_mutually_exclusive_group()
    pick.add_argument('--case', action='append', metavar='NAME', help='run a case from --list (repeat for more)')
    pick.add_argument('--shard', metavar='I/N', help='run shard I of N of the cases (check.sh pool jobs, T-0860)')
    st.add_argument('--list', action='store_true', help='print the case names (of the shard) and run nothing')
    a = ap.parse_args(argv)
    if a.cmd == 'open' and a.claim and (a.dry_run or a.no_claim):
        ap.error('--claim takes no --dry-run or --no-claim')
    if a.cmd == 'open' and a.by and not a.claim:
        ap.error('--by needs --claim')
    if a.cmd == 'sweep' and a.delete_branches and not a.apply:
        ap.error('--delete-branches needs --apply')
    if a.cmd == 'list' and a.fail and not a.stale:
        ap.error('--fail needs --stale')
    if a.cmd == 'list' and a.ready and (a.all or a.stale):
        ap.error('--ready takes no --all or --stale')
    if a.cmd == 'list' and a.overlap and (a.all or a.stale or a.ready or a.json):
        ap.error('--overlap takes no --all, --stale, --ready or --json')
    if a.cmd == 'list' and a.together and (a.all or a.stale or a.ready or a.json or a.overlap):
        ap.error('--together takes no --all, --stale, --ready, --json or --overlap')
    if a.cmd == 'finish' and a.approved is not None:
        import dispatch  # local as in agent_flags
        a.approved = ' '.join(a.approved.split())
        if not dispatch.APPROVAL_RE.match(a.approved):  # LOOSE-WHO
            ap.error('--approved takes "<who: why>": who approved, a colon, and why')
        if a.no_ticket:  # LOOSE-TICKET
            ap.error('--approved takes a lane with a ticket, whose ## Outcome keeps it')
    if a.cmd == 'selftest':
        try:
            shards.parse_spec(a.shard) if a.shard else None
        except ValueError as e:
            print(f'lanes.py: {e}', file=sys.stderr)
            return 2
        return selftest(a.case or a.shard, a.list)
    if plugin_min.check_stale(warn_only=a.cmd in plugin_min.READ_ONLY):  # T-0808, T-0877: an older cache folder refuses
        return 2
    try:
        if a.cmd == 'open':
            ids = merge_tickets(a.ticket, a.tickets)
            a.kind = a.kind or ('standalone' if a.agent and not ids else 'fanout')
            if a.kind == 'live' and (ids or a.claim):  # T-0870: before claim_tickets writes a claim
                print('kind live takes no --ticket or --claim: a ticket lane is --kind solo --ticket <id> --claim')
                return 1
            if a.claim and ids:  # T-1254: a lane to reuse, or a host's checkout, must not be claimed for a second one
                spot = locate(Ctx('.'), a.name, a.kind, ids, family(a.agent or tickets.claim_by('', os.environ)),
                              a.by or a.agent or tickets.claim_by('', os.environ), bool(a.by or a.agent), a.base, a.into, a.path,
                              a.branch, Path('.', a.root or '.sdlc'), True)
                if spot['action'] != 'open':
                    print({'stay': f'stay in {spot["path"]}: ', 'blocked': '', 'reuse': f'reused {spot["lane"]} at {spot["path"]} '
                           f'(branch {spot["branch"]}, into {spot["into"]}); no lane opened: '}[spot['action']] + spot['reason'])
                    return 0 if spot['action'] == 'reuse' else 1
            undo = []
            if a.claim:
                r = claim_tickets(ids, a.root or '.sdlc', a.by)
                print(r['message'])
                if r['rc']:
                    return r['rc']
                undo = r['claimed'] if Ctx('.').cfg['write_areas'] else []
            try:
                r = open_lane(a.name, base=a.base, into=a.into, tickets=ids, kind=a.kind, title=a.title, root=a.root,
                              dry_run=a.dry_run, path=a.path, branch=a.branch, check_claim=not a.no_claim,
                              record_branch=True, lock=True, agent=a.agent, steer=True)
            except (LaneError, OSError) as e:
                if not undo:
                    raise
                r = result(1, f'lanes.py: {e}')
            print(r['message'])
            if r['rc'] and undo:  # AREA-UNCLAIM
                print('\n'.join(unclaim_tickets(undo, a.root or '.sdlc')))
            return r['rc']
        if a.cmd == 'probe':
            r = probe(a.name, a.kind, a.ticket, a.agent, base=a.base, into=a.into, path=a.path, branch=a.branch)
            print(json.dumps(r, indent=2) if a.json else '\n'.join(probe_lines(r)))
            return 1 if r['action'] == 'blocked' else 0
        if a.cmd == 'close':
            r = close_lane(a.target, into=a.into, discard=a.discard, dry_run=a.dry_run, force=a.force)
            print(r['message'])
            return r['rc']
        if a.cmd == 'finish':
            import messages, ticket_issues  # T-1305: the close step reads them after main has the new files
            return finish(a.target, backup=a.backup, private_notes=a.private_notes, transcript=a.transcript, verifier_transcript=a.verifier_transcript,
                          solo_agent_id=a.solo_agent_id, verifier_agent_id=a.verifier_agent_id, no_ticket=a.no_ticket,
                          allow_root=a.allow_root, force=a.force, approved=a.approved)
        if a.cmd == 'ready':
            r = ready(a.target, ticket=a.ticket, notify_cmd=a.notify_cmd)
            print(r['message'])
            return r['rc']
        if a.cmd == 'status':
            rows = lane_status()
            print(json.dumps(rows, indent=2) if a.json else '\n'.join(status_lines(rows)))
            return 0
        if a.cmd == 'who':
            hits = who()
            if a.json:
                print(json.dumps(dict(who='factory' if hits else 'none', hits=hits), indent=2))
            for h in hits if not a.json else ():
                print(f'factory {h["session"]} {h["evidence"]}')
            if not hits and not a.json:
                print('none')
            return 0
        if a.cmd == 'list' and a.together:
            print('\n'.join(together(a.together)))
            return 0
        if a.cmd == 'list' and a.overlap:
            for lane, path in overlap(a.overlap):
                print(f'overlap {lane} {path}')
            for lane, glob, mode in claimed(a.overlap):  # T-0874
                print(f'claimed {lane} {glob}' + (' (append)' if mode == 'append' else ''))
            return 0
        if a.cmd == 'list' and a.ready:
            rows = ready_rows()
            if a.json:
                print(json.dumps(rows, indent=2))
            for r in rows if not a.json else ():
                print(f'{r["ticket"]}  {r["lane"] or "(no lane)"}  {r["sha"]}  {r["path"] or "-"}' + ('  stale' if r['stale'] else ''))
            return 0
        if a.cmd == 'sweep':
            res, rc = sweep(apply=a.apply, branches=a.delete_branches)
            if a.json:
                print(json.dumps(res, indent=2))
            for r in res if not a.json else ():
                print(r['message'] + ('\n' + r['detail'] if r.get('detail') else ''))
            return rc
        if a.cmd == 'list':
            rows = list_lanes(all_=a.all, stale=a.stale)
            if a.json:
                print(json.dumps(rows, indent=2))
            else:
                for r in rows:
                    print(f'{r["state"]:<16} {r["lane"]}  {r["branch"] or "(detached)"}  {r["path"]}' +
                          (f'  {r["description"]}' if r['description'] else '') +
                          (f'  {r["ticket"]} verifier {r["verdict"] or "none"}' if r['ticket'] else '') +
                          (f'  areas: {", ".join(r["areas"])}' if r.get('areas') else ''))
            return 1 if (a.stale and a.fail and rows) else 0
        if a.cmd == 'check':
            found, rc = check(warn=a.warn)
            for f in found:
                print(f)
            if not found:
                print('check: ok')
            return rc
        if a.cmd == 'port':
            port, msg = port_of(a.path)
            print(msg, file=sys.stdout if port else sys.stderr)
            return 0 if port else 1
        if a.cmd == 'archive':
            if a.acmd == 'list':
                for e in archive_list(a.branch):
                    print(f'{e["date"]} {e["branch"]} {e["sha"]} {e["reason"] or "-"} {e["title"]}'.rstrip())
                return 0
            rc, msg = archive_restore(a.spec)
            print(msg)
            return rc
        if a.cmd in ('claim', 'claims', 'owners'):
            return claims_cli(a)
        if a.cmd == 'orphans':
            for sha, ref, subject, n in orphans():
                print(f'{sha} {ref} {subject} ({n} files)')
            return 0
    except LaneError as e:
        print(f'lanes.py: {e}', file=sys.stderr)
        return 1
    return 2


def selftest(spec=None, listing=False):
    """Run or list the cases of lanes_tests/; no other command loads that folder."""
    import lanes_tests
    return lanes_tests.run_tests(spec, listing)


if __name__ == '__main__':
    sys.exit(main())

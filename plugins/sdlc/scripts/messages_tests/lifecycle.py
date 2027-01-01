import copy
import datetime
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from .fixtures import Box, ST_FAR, ST_ID, ST_TS, ST_TS_FMT, st_fail
from .concurrency import st_finish, st_readers
from .entries import ST_ENTRY_FILES, st_commands, st_entries, st_section


# ---------------------------------------------------------------- lifecycle cases (T-0380)

def st_kv(out):
    """The `key: value` lines of an activation or status report, first occurrence of each key."""
    got = {}
    for line in out.splitlines():
        key, sep, value = line.partition(': ')
        if sep:
            got.setdefault(key, value)
    return got


def st_act(b, worker, kind='messenger', *extra, receiver='bob', interval='10', window='600'):
    return b.ok('activate', '--receiver', receiver, '--worker', worker, '--kind', kind,
                '--interval', interval, '--window', window, *extra)


def st_status(b, receiver='bob', *extra):
    r = b.run('status', '--receiver', receiver, *extra)
    return r.returncode, st_kv(r.stdout.decode('utf-8')), r.stderr.decode('utf-8', 'replace')


def case_activation_report(h):
    b = Box(h)
    b.reg('bob', 'claude', 'sess-1')
    b.send(receiver='bob', topic='one')
    claimed, _ = b.send(receiver='bob', topic='two')
    b.send(receiver='bob', topic='three')
    b.ok('read', claimed, '--receiver', 'bob')
    t0 = datetime.datetime.now(datetime.timezone.utc)
    kv = st_kv(st_act(b, 'inbox-repo-bob', 'messenger', '--parent', 'team-lead', '--counterpart', 'alice',
                      '--allow', 'reply,ack', '--stop', 'stop after 5 reports'))
    if kv.get('mailbox') != b.mbox:
        st_fail(f'activation named mailbox {kv.get("mailbox")!r}, expected {b.mbox!r}')
    if not (kv.get('receiver', '').startswith('bob') and 'harness claude' in kv.get('receiver', '')):
        st_fail(f'activation receiver line: {kv.get("receiver")!r}')
    if (kv.get('new'), kv.get('pending')) != ('2', '1'):
        st_fail(f'activation counts new={kv.get("new")!r} pending={kv.get("pending")!r}, expected 2 and 1')
    if kv.get('interval') != '10 s':
        st_fail(f'activation interval {kv.get("interval")!r}, expected "10 s"')
    expires = kv.get('expires', '')
    if ST_TS.fullmatch(expires) is None:
        st_fail(f'activation expires {expires!r} is not a timestamp')
    ahead = (datetime.datetime.strptime(expires, ST_TS_FMT).replace(tzinfo=datetime.timezone.utc) - t0).total_seconds()
    if not 590 <= ahead <= 620:
        st_fail(f'activation expires {ahead:.0f} s ahead, expected the 600 s window')
    delivery = kv.get('parent-delivery', '')
    if 'idle' not in delivery or 'not woken' not in delivery:
        st_fail(f'activation parent-delivery line does not state the idle limitation: {delivery!r}')
    if not kv.get('route', '').startswith('active-turn'):
        st_fail(f'activation route {kv.get("route")!r}, expected active-turn')
    scope = kv.get('scope', '')
    for want in ('counterpart alice', 'allowed reply,ack', 'stop after 5 reports', 'never authorization'):
        if want not in scope:
            st_fail(f'activation scope line {scope!r} lacks {want!r}')
    if kv.get('parent') != 'team-lead' or kv.get('status') != 'listening':
        st_fail(f'activation parent={kv.get("parent")!r} status={kv.get("status")!r}')
    sup = st_kv(st_act(b, 'inbox-repo-bob', 'messenger', '--route', 'supervisor',
                           '--authorized-by', 'user 2026-10-08'))
    if 'supervisor.py' not in sup.get('route', '') or 'user 2026-10-08' not in sup['route']:
        st_fail(f'supervisor route does not name supervisor.py: {sup.get("route")!r}')
    for args, want in ((('--receiver', 'nobody', '--worker', 'w', '--kind', 'messenger'), 'not registered'),
                        (('--receiver', 'bob', '--kind', 'messenger'), '--worker'),
                        (('--receiver', 'bob', '--worker', 'w'), '--kind'),
                        (('--receiver', 'bob', '--worker', 'w', '--kind', 'bogus'), '--kind'),
                        (('--receiver', 'bob', '--worker', 'inbox-repo-bob', '--kind', 'messenger', '--window', '0'), '--window'),
                        (('--receiver', 'bob', '--worker', 'inbox-repo-bob', '--kind', 'messenger', '--interval', '0'), '--interval'),
                        (('--receiver', 'bob', '--worker', 'inbox-repo-bob', '--kind', 'messenger', '--allow', 'publish'), '--allow'),
                        (('--receiver', 'bob', '--worker', 'inbox-repo-bob', '--kind', 'messenger', '--route', 'cron'), '--route'),
                        (('--receiver', 'bob', '--worker', 'inbox-repo-bob', '--kind', 'messenger', '--route', 'supervisor'),
                         '--authorized-by')):
        b.refused('activate', *args, want=want)


def case_lease_handoff(h):
    b = Box(h)
    b.reg('bob', 'claude', 'sess-1')
    st_act(b, 'inbox-repo-bob', 'messenger')
    b.refused('activate', '--receiver', 'bob', '--worker', 'idle-watcher', '--kind', 'watcher',
              want='already served by inbox-repo-bob')
    st_act(b, 'inbox-repo-bob', 'messenger')  # the holder re-arming itself is not a duplicate
    rival = Box(h)
    rival.reg('bob', 'claude', 'sess-1')
    procs = [subprocess.Popen([sys.executable, h.me, 'activate', '--receiver', 'bob', '--worker', w, '--kind', k,
                               '--interval', '10', '--window', '600'], cwd=rival.repo, env=h.env,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
             for w, k in (('inbox-repo-bob', 'messenger'), ('idle-watcher', 'watcher'))]
    results = st_finish(procs)
    if sorted(code for code, _ in results) != [0, 1] or not any('already served' in err for _, err in results):
        st_fail(f'two simultaneous activations should give one winner and one refusal: {results}')
    code, kv, _ = st_status(rival)
    if code != 0 or kv.get('worker', '').split(' ')[0] not in ('inbox-repo-bob', 'idle-watcher'):
        st_fail(f'after the activation race status said {code} {kv}')
    # handoff from the active messenger to the idle-host watcher, with a message in flight
    mid, _ = b.send(receiver='bob', sender='alice', topic='handoff q', follow_up='true')
    b.ok('release', '--receiver', 'bob', '--worker', 'inbox-repo-bob', '--reason', 'handoff to idle watcher')
    b.refused('beat', '--receiver', 'bob', '--worker', 'inbox-repo-bob', want='stopped')
    st_act(b, 'idle-watcher', 'watcher')
    b.ok('beat', '--receiver', 'bob', '--worker', 'idle-watcher')
    b.refused('beat', '--receiver', 'bob', '--worker', 'inbox-repo-bob', want='idle-watcher')
    results = st_finish(st_readers(h, b, mid, h.env, 2))
    if sorted(code for code, _ in results) != [0, 1] or not any('already claimed' in err for _, err in results):
        st_fail(f'the messenger and the watcher claiming one message gave {results}, expected one winner')
    b.ok('reply', mid, 'handled once')
    b.refused('reply', mid, 'handled twice', want='already replied')
    replies = [m for m in b.messages(('new',)) if m[1] == 'alice']
    if len(replies) != 1:
        st_fail(f'{len(replies)} replies reached alice, expected exactly one')


def case_lease_liveness(h):
    b = Box(h)
    b.reg('bob', 'claude', 'sess-1')
    st_act(b, 'inbox-repo-bob', 'messenger')
    code, kv, _ = st_status(b)
    if code != 0 or kv.get('status') != 'listening':
        st_fail(f'a fresh lease should be listening: {code} {kv}')
    b.ok('beat', '--receiver', 'bob', '--worker', 'inbox-repo-bob')
    # a poller that went quiet: no beat for three intervals
    now = datetime.datetime.now(datetime.timezone.utc)
    code, kv, _ = st_status(b, 'bob', '--now', (now + datetime.timedelta(seconds=45)).strftime(ST_TS_FMT))
    if code != 3 or kv.get('status') != 'stalled' or 'not listening' not in kv.get('listening', ''):
        st_fail(f'a lease silent for 45 s at a 10 s interval should be stalled: {code} {kv}')
    # past the window
    code, kv, _ = st_status(b, 'bob', '--now', ST_FAR)
    if code != 3 or kv.get('status') != 'expired' or 'not listening' not in kv.get('listening', ''):
        st_fail(f'a lease past its window should be expired, not listening: {code} {kv}')
    # an error exit, recorded
    b.ok('release', '--receiver', 'bob', '--worker', 'inbox-repo-bob', '--failed', '--reason', 'tool crashed')
    code, kv, _ = st_status(b)
    if code != 3 or kv.get('status') != 'failed' or 'tool crashed' not in kv.get('reason', ''):
        st_fail(f'a failed worker should show failed with its reason: {code} {kv}')
    # early completion: a worker that ended before its deadline is stopped whatever it said
    st_act(b, 'inbox-repo-bob', 'messenger')
    b.ok('release', '--receiver', 'bob', '--worker', 'inbox-repo-bob', '--reason', 'completed before the deadline')
    code, kv, _ = st_status(b)
    if code != 3 or kv.get('status') != 'stopped' or 'completed before the deadline' not in kv.get('reason', ''):
        st_fail(f'an early completion should show stopped before its window ends: {code} {kv}')
    b.refused('release', '--receiver', 'bob', '--worker', 'someone-else', '--reason', 'x', want='not the holder')
    code, kv, _ = st_status(b, 'carol')
    if code != 3 or kv.get('status') != 'none':
        st_fail(f'a receiver with no lease should show none: {code} {kv}')
    # real time: a one second window really expires, and a quiet poller is really replaced, said aloud
    short_window, quiet = Box(h), Box(h)
    for box, window in ((short_window, '1'), (quiet, '600')):
        box.reg('bob', 'claude', 'sess-1')
        st_act(box, 'inbox-repo-bob', 'messenger', interval='1', window=window)
    time.sleep(3.6)
    code, kv, _ = st_status(short_window)
    if code != 3 or kv.get('status') != 'expired':
        st_fail(f'a one second window should have expired: {code} {kv}')
    short_window.refused('beat', '--receiver', 'bob', '--worker', 'inbox-repo-bob', want='expired')
    code, kv, _ = st_status(quiet)
    if code != 3 or kv.get('status') != 'stalled':
        st_fail(f'a poller silent for 3.6 s at a 1 s interval should be stalled: {code} {kv}')
    kv = st_kv(st_act(quiet, 'replacement', 'messenger', interval='1'))
    if 'inbox-repo-bob (stalled' not in kv.get('replaced', ''):
        st_fail(f'taking over a stalled lease did not say what it replaced: {kv}')


def case_watch_lapse(h):
    """T-0396: a watch past its expiry reads as a lapsed reader, not a healthy idle poller, and renew clears it."""
    b = Box(h)
    b.reg('bob', 'claude', 'sess-1')
    st_act(b, 'watch-bob', 'watcher', interval='1', window='1')
    code, kv, _ = st_status(b)
    if code != 0 or kv.get('reader alive') != 'yes' or 'lapsed' in kv:
        st_fail(f'a fresh watch should read reader alive yes with no lapsed line: {code} {kv}')
    time.sleep(2.2)
    code, kv, _ = st_status(b)
    if code != 3 or kv.get('status') != 'expired' or not kv.get('reader alive', '').startswith('no') \
            or not kv.get('lapsed', '').startswith('yes'):
        st_fail(f'a watch past its 1 s expiry should be lapsed with reader alive no: {code} {kv}')
    r = b.run('handshake', '--receiver', 'bob', '--sender', 'alice', '--timeout', '1', '--interval', '1')
    out = r.stdout.decode('utf-8')
    if r.returncode != 3 or 'watch lapsed' not in out or 'renew' not in out:
        st_fail(f'a handshake against a lapsed watch exited {r.returncode} and printed {out!r}, expected exit 3 '
                f'naming the lapsed watch and renew')
    b.refused('renew', '--receiver', 'bob', '--worker', 'someone-else', want='not the holder')
    out = b.ok('renew', '--receiver', 'bob', '--worker', 'watch-bob', '--window', '600')
    if 'renewed bob' not in out:
        st_fail(f'renew printed {out!r}')
    code, kv, _ = st_status(b)
    if code != 0 or kv.get('status') != 'listening' or kv.get('reader alive') != 'yes' or 'lapsed' in kv:
        st_fail(f'a renewed watch should be listening with no lapsed line: {code} {kv}')
    # a released watch is ended, not lapsed: renew refuses it and only activate starts a new one
    b.ok('release', '--receiver', 'bob', '--worker', 'watch-bob', '--reason', 'done')
    b.refused('renew', '--receiver', 'bob', '--worker', 'watch-bob', want='activate')
    b.refused('renew', '--receiver', 'carol', '--worker', 'watch-bob', want='no activated worker')


def case_watch_command(h):
    """T-0397: `watch` polls, beats and renews in one process, so status reads a working reader as listening."""
    b = Box(h)
    b.reg('bob', 'claude', 'sess-1')
    # a 3 s window at a 1 s interval: listening past 3 x interval and past the window needs both beat and renew
    st_act(b, 'watch-bob', 'watcher', interval='1', window='3')
    mid, _ = b.send(receiver='bob', topic='seen once')
    p = subprocess.Popen([sys.executable, h.me, 'watch', '--receiver', 'bob', '--worker', 'watch-bob',
                          '--interval', '1', '--timeout', '30'], cwd=b.repo, env=h.env, stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        time.sleep(4.6)
        code, kv, _ = st_status(b)
        if code != 0 or kv.get('status') != 'listening' or kv.get('reader alive') != 'yes' or 'lapsed' in kv:
            st_fail(f'a receiver run through watch for 4.6 s at a 1 s interval should read listening: {code} {kv}')
        if p.poll() is not None:
            st_fail(f'watch ended early with exit {p.returncode}')
    finally:
        p.kill()
        out, err = (x.decode('utf-8', 'replace') for x in p.communicate())
    if [x.split('\t')[0] for x in out.splitlines()] != [mid]:
        st_fail(f'watch should report the waiting message exactly once: {out!r} {err!r}')
    # the watcher stopped: no more beats, so the receiver reads stalled, never listening
    time.sleep(3.6)
    code, kv, _ = st_status(b)
    if code != 3 or kv.get('status') not in ('stalled', 'expired') or not kv.get('reader alive', '').startswith('no'):
        st_fail(f'a receiver whose watch stopped should read stalled: {code} {kv}')
    b.refused('watch', '--receiver', 'bob', '--worker', 'someone-else', '--timeout', '1', want='not the holder')
    b.refused('watch', '--receiver', 'carol', '--worker', 'watch-bob', '--timeout', '1', want='no activated worker')
    b.refused('watch', '--receiver', 'bob', '--worker', 'watch-bob', '--timeout', '0', want='--timeout must be')
    b.ok('release', '--receiver', 'bob', '--worker', 'watch-bob', '--reason', 'done')
    b.refused('watch', '--receiver', 'bob', '--worker', 'watch-bob', '--timeout', '1', want='activate')


def st_installed(h, version='0.22.0'):
    """A copy of this script laid out like the plugin cache (<cache>/sdlc/<version>/scripts), as a Harness."""
    cache = h.fresh('cache')
    scripts = os.path.join(cache, 'sdlc', version, 'scripts')
    os.makedirs(scripts)
    shutil.copy(h.me, scripts)
    shutil.copy(os.path.join(os.path.dirname(h.me), 'roots.py'), scripts)  # messages.py imports it (T-0926)
    h2 = copy.copy(h)
    h2.me = os.path.join(scripts, 'messages.py')
    h2.tmp, h2.n = h.fresh('upd'), 0
    os.makedirs(h2.tmp)
    return h2, os.path.join(cache, 'sdlc')


def case_entry_survives_update(h):
    """T-0401: no entry file names a versioned cache folder, and the documented watch loop survives a plugin update."""
    h2, plugin = st_installed(h)
    b = Box(h2)
    b.reg('bob', 'claude', 'sess-1')
    b.send(receiver='bob', topic='before the update')
    b.ok('activate', '--receiver', 'bob', '--worker', 'watch-bob', '--kind', 'watcher', '--interval', '1',
         '--window', '60')
    texts = {}
    for rel in ST_ENTRY_FILES:
        texts[rel] = st_entries(b)[rel].decode('utf-8')
    for rel, text in texts.items():
        if rel.endswith('.md') and re.search(r'sdlc/[0-9]+\.[0-9]+|' + re.escape(plugin), text):
            st_fail(f'{rel} names a versioned plugin folder; it would break on the next plugin update')
    watch = [c for c in st_commands(st_section(texts['AGENTS.md'], '## Activate a worker')) if ' watch ' in c]
    if not watch:
        st_fail('the Activate a worker section has no `python3 ... watch` command')
    fill = {'<name>': 'bob', '<worker>': 'watch-bob'}
    argv = None
    for cmd in watch:
        for k, v in fill.items():
            cmd = cmd.replace(k, v)
        argv = shlex.split(cmd)
        if '--receiver' in argv:
            break
    if argv is None or '--receiver' not in argv:
        st_fail(f'no documented watch command names --receiver: {watch}')
    os.rename(os.path.join(plugin, '0.22.0'), os.path.join(plugin, '0.22.1'))  # the plugin update
    r = subprocess.run([sys.executable, h2.me, 'status', '--receiver', 'bob'], cwd=b.repo, env=h.env,
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode == 0:
        st_fail('the old versioned script path still runs after the version folder was renamed: the simulation is void')
    r = subprocess.run(argv + ['--timeout', '2'], cwd=b.repo, env=h.env, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    if r.returncode != 0:
        st_fail(f'the documented watch command exited {r.returncode} after the update: '
                f'{r.stderr.decode("utf-8", "replace").strip()}')
    if not ST_ID.match(r.stdout.decode('utf-8').split('\t')[0]):
        st_fail(f'the documented watch command did not report the waiting message: {r.stdout!r}')
    # the other documented commands run through the same entry point
    argv = shlex.split(st_commands(st_section(texts['AGENTS.md'], '## Send'))[0])
    r = subprocess.run(argv[:2] + ['count', '--receiver', 'bob'], cwd=b.repo, env=h.env, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    if r.returncode != 0 or r.stdout.strip() != b'1':
        st_fail(f'count through the documented entry point after the update: {r.returncode} {r.stdout!r} {r.stderr!r}')
    # no version folder left at all: one clear line naming the way out, not a traceback
    shutil.rmtree(os.path.join(plugin, '0.22.1'))
    r = subprocess.run(argv[:2] + ['count', '--receiver', 'bob'], cwd=b.repo, env=h.env, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    err = r.stderr.decode('utf-8', 'replace')
    if r.returncode == 0 or 'Traceback' in err or 'CLAUDE_PLUGIN_ROOT' not in err:
        st_fail(f'with no plugin folder left the entry point should say where to look: {r.returncode} {err!r}')


def case_beat_keeps_window(h):
    """T-0401: beat never extends the activate window; watch and renew do."""
    b = Box(h)
    b.reg('bob', 'claude', 'sess-1')
    st_act(b, 'watch-bob', 'watcher', interval='1', window='3')
    first = st_kv(b.ok('status', '--receiver', 'bob')).get('renew-by')
    time.sleep(1.2)
    b.ok('beat', '--receiver', 'bob', '--worker', 'watch-bob')
    if st_kv(b.ok('status', '--receiver', 'bob')).get('renew-by') != first:
        st_fail('beat moved the expiry; it must only stamp last_beat')
    b.run('watch', '--receiver', 'bob', '--worker', 'watch-bob', '--interval', '1', '--timeout', '2')
    if st_kv(b.ok('status', '--receiver', 'bob')).get('renew-by') <= first:
        st_fail('watch did not extend the window past the first expiry')


def case_round_trip(h):
    b = Box(h)
    b.reg('alice', 'human')
    mid, _ = b.send('--kind', 'question', receiver='bob', sender='alice', topic='roles ping', follow_up='true')
    out = b.ok('wait', '--receiver', 'bob', '--timeout', '5', '--interval', '1')
    if not out.startswith(mid + '\t'):
        st_fail(f'wait did not list the new message: {out!r}')
    b.only(mid, 'new', 'bob')
    b.ok('read', mid, '--receiver', 'bob')
    b.only(mid, 'read', 'bob')
    b.refused('ack', mid, '--outcome', 'too early', want='no reply')
    reply_path = b.ok('reply', mid, 'PARENT-HANDLED').rstrip('\n')
    rid = os.path.basename(reply_path)[:-3]
    b.only(rid, 'new', 'alice')
    fields, _ = b.load('new', 'alice', rid)
    if fields['follow_up_requested'] != 'false' or fields.get('re') != mid or fields['receiver'] != 'alice':
        st_fail(f'the reply is not a final answer to {mid}: {fields}')
    b.ok('ack', mid, '--outcome', 'replied')
    b.only(mid, 'done', 'bob')
    first = b.load('done', 'bob', mid)[0]
    if not first['send_time'] <= first['read_time'] <= first['ack_time'] or first['outcome'] != 'replied':
        st_fail(f'the original was acknowledged out of order: {first}')
    out = b.ok('wait', '--receiver', 'alice', '--timeout', '5', '--interval', '1')
    if not out.startswith(rid + '\t'):
        st_fail(f'the counterpart was not offered the reply: {out!r}')
    b.ok('read', rid, '--receiver', 'alice')
    b.ok('ack', rid, '--outcome', 'receipt: reply received')  # a final receipt asks for nothing back
    final = sorted((s, r, m) for s, r, m in b.messages())
    if final != sorted([('done', 'alice', rid), ('done', 'bob', mid)]):
        st_fail(f'the round trip left {final}, expected two messages in done/ and nothing else')
    for who in ('alice', 'bob'):
        r = b.run('wait', '--receiver', who, '--timeout', '1', '--interval', '1')
        if r.returncode != 3:
            st_fail(f'{who} still has something to read after the round trip: {r.stdout!r}')
    b.refused('send', '--receiver', 'bob', '--sender', 'alice', '--topic', 'receipt', '--follow-up', 'true',
              '--kind', 'ack', 'thanks', want='acknowledgment')
    b.refused('reply', mid, 'a second answer', want='already replied')

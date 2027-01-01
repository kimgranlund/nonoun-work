import os
import shutil
import subprocess
import sys
import time
from .fixtures import Box, Harness, SelftestFail, st_fail


def st_wait_present(h):
    """A wait on a box holding one message for bob returns it at once and leaves the mailbox unchanged."""
    b = Box(h)
    mid, path = b.send()
    before = b.snap()
    t0 = time.monotonic()
    r = b.run('wait', '--receiver', 'bob', '--interval', '5', '--timeout', '3')
    took = time.monotonic() - t0
    if r.returncode != 0:
        st_fail(f'wait exited {r.returncode}: {r.stderr.decode("utf-8", "replace").strip()}')
    if took >= 2:
        st_fail(f'wait took {took:.2f} s')
    out = r.stdout.decode('utf-8', 'replace')
    if out != f'{mid}\t{path}\n':
        st_fail(f'wait printed {out!r}')
    after = b.snap()
    if after != before:
        changed = sorted((set(before) ^ set(after)) | {k for k in set(before) & set(after) if before[k] != after[k]})
        st_fail(f'wait changed the mailbox: {changed}')
    b.only(mid, 'new', 'bob')
    if b.load('new', 'bob', mid)[0].get('read_time') != '':
        st_fail('wait stamped read_time')


def case_wait_present(h):
    st_wait_present(h)


def case_wait_wakes(h):
    b = Box(h)
    t0 = time.monotonic()
    p = subprocess.Popen([sys.executable, h.me, 'wait', '--receiver', 'bob', '--timeout', '10', '--interval', '1'],
                         cwd=b.repo, env=h.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE)
    try:
        time.sleep(1.5)
        mid, _ = b.send()
        try:
            out, err = p.communicate(timeout=max(0.1, 10 - (time.monotonic() - t0)))
        except subprocess.TimeoutExpired:
            st_fail('wait did not exit within 10 s of its start')
        took = time.monotonic() - t0
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
    if p.returncode != 0:
        st_fail(f'wait exited {p.returncode}: {err.decode("utf-8", "replace").strip()}')
    if took > 10:
        st_fail(f'wait took {took:.2f} s')
    got = out.decode('utf-8', 'replace').split('\t', 1)[0]
    if got != mid:
        st_fail(f'wait printed {out!r}, expected the id {mid} first')


def case_wait_timeout(h):
    b = Box(h)
    b.send(receiver='carol')
    before = b.snap()
    r = b.run('wait', '--receiver', 'bob', '--timeout', '1', '--interval', '1')
    if r.returncode != 3:
        st_fail(f'wait exited {r.returncode}, expected 3: {r.stderr.decode("utf-8", "replace").strip()}')
    if r.stdout != b'no new messages\n':
        st_fail(f'wait printed {r.stdout!r}, expected no new messages')
    if b.snap() != before:
        st_fail('a timed-out wait changed the mailbox')


def case_wait_refused(h):
    b = Box(h)
    b.send()  # a message for bob, so a wait that wrongly accepts a value exits 0 at once
    b.refused('wait', want='--receiver is required')
    b.refused('wait', '--receiver', 'Bob', want='--receiver must match')
    for value in ('601', '0', '1.5'):
        b.refused('wait', '--receiver', 'bob', '--timeout', value, want='--timeout must be an integer from 1 to 600')
    for value in ('abc', '0'):
        b.refused('wait', '--receiver', 'bob', '--interval', value, want='--interval must be an integer of at least 1')


def case_wait_skips(h):
    b = Box(h)
    b.put('bob', '20260101T000000000000Z-alice-garbage', b'not a message\n')
    b.send(receiver='carol')
    r = b.run('wait', '--receiver', 'bob', '--timeout', '1', '--interval', '1')
    if r.returncode != 3 or r.stdout != b'no new messages\n':
        st_fail(f'wait with only a malformed file and another receiver\'s message exited {r.returncode} '
                f'and printed {r.stdout!r}: {r.stderr.decode("utf-8", "replace").strip()}')
    mid, path = b.send()
    r = b.run('wait', '--receiver', 'bob', '--timeout', '3', '--interval', '1')
    if r.returncode != 0 or r.stdout.decode('utf-8', 'replace') != f'{mid}\t{path}\n':
        st_fail(f'wait exited {r.returncode} and printed {r.stdout!r}, expected only {mid}: '
                f'{r.stderr.decode("utf-8", "replace").strip()}')


def case_wait_no_body(h):
    b = Box(h)
    marker = 'WAIT-BODY-MARKER-7f3a'
    b.send(body=f'secret {marker} text')
    r = b.run('wait', '--receiver', 'bob', '--timeout', '2', '--interval', '1')
    if r.returncode != 0:
        st_fail(f'wait exited {r.returncode}: {r.stderr.decode("utf-8", "replace").strip()}')
    if marker.encode('utf-8') in r.stdout or marker.encode('utf-8') in r.stderr:
        st_fail('wait printed the message body')


def case_wait_claim_control(h):
    anchor = 'ready = wait_' + 'ready(mbox, receiver)'
    with open(h.me, encoding='utf-8') as f:
        src = f.read()
    if src.count(anchor) != 1:
        st_fail(f'the anchor {anchor!r} occurs {src.count(anchor)} times in {h.me}, expected once')
    patched = (anchor + "; [(os.makedirs(os.path.join(mbox, 'read', receiver), exist_ok=True), "
               "claim(p, msg_path(mbox, 'read', receiver, m))) for m, p in ready]")
    d = h.fresh('claiming')
    os.mkdir(d)
    copy = os.path.join(d, 'messages.py')
    with open(copy, 'w', encoding='utf-8') as f:
        f.write(src.replace(anchor, patched))
    shutil.copy(os.path.join(os.path.dirname(h.me), 'roots.py'), d)  # the copy imports it (T-0926)
    t2 = h.fresh('claiming-harness')
    os.mkdir(t2)
    h2 = Harness(t2)
    h2.me = copy
    try:
        st_wait_present(h2)
    except SelftestFail as e:
        if not str(e).startswith('wait changed the mailbox'):
            st_fail(f'the claiming copy failed another check first: {e}')
    else:
        st_fail('the state check passed a wait that claims the message')


def st_backlog_rows(out):
    lines = out.split('\n')
    if lines[-1] != '':
        st_fail(f'backlog output does not end in a newline: {out!r}')
    return lines[0], [x.split('\t') for x in lines[1:-1]]


def case_backlog(h):
    b = Box(h, local=True)
    old, _ = b.send(topic='old one', follow_up='true')
    b.ok('read', old, '--receiver', 'bob')
    b.send(receiver='carol', topic='other')  # another receiver's new message
    carol_old, _ = b.send(receiver='carol', topic='carol claimed')
    b.ok('read', carol_old, '--receiver', 'carol')
    b.refused('backlog', want='--receiver is required')
    before = b.snap()
    out = b.ok('backlog', '--receiver', 'bob')
    status, rows = st_backlog_rows(out)
    if status != '1 previously claimed message remains unacknowledged (1 listed).':
        st_fail(f'backlog status line was {status!r}')
    fields, _ = b.load('read', 'bob', old)
    want = [old, 'alice', 'old one', fields['send_time'], fields['read_time'], 'true']
    if rows != [want]:
        st_fail(f'backlog rows were {rows}, expected {[want]}')
    if carol_old in out or 'carol' in out:
        st_fail('backlog listed another receiver')
    if b.snap() != before:
        st_fail('backlog without --once changed the mailbox')
    if st_backlog_rows(b.ok('backlog', '--receiver', 'bob'))[1] != [want]:
        st_fail('backlog without --once did not repeat')
    # new queue empty, read queue nonempty: --once surfaces it once, a second poll does not repeat it
    if b.ok('count', '--receiver', 'bob') != '0\n':
        st_fail('bob still has a new message')
    status, rows = st_backlog_rows(b.ok('backlog', '--receiver', 'bob', '--once'))
    if rows != [want]:
        st_fail(f'the first --once run listed {rows}, expected {[want]}')
    status, rows = st_backlog_rows(b.ok('backlog', '--receiver', 'bob', '--once'))
    if rows != [] or status != '1 previously claimed message remains unacknowledged (0 listed).':
        st_fail(f'the second --once run repeated the backlog: {status!r} {rows}')
    if b.load('read', 'carol', carol_old)[0]['read_time'] == '':
        st_fail('the other receiver\'s claimed message lost its read_time')
    # a new arrival is still claimable and listed after it is claimed; a still-unacked old one is not repeated
    new, _ = b.send(topic='fresh')
    if b.ok('wait', '--receiver', 'bob', '--timeout', '1').split('\t', 1)[0] != new:
        st_fail('wait did not return the new arrival')
    b.ok('read', new, '--receiver', 'bob')
    status, rows = st_backlog_rows(b.ok('backlog', '--receiver', 'bob', '--once'))
    if [r[0] for r in rows] != [new] or not status.startswith('2 previously claimed messages remain'):
        st_fail(f'the third --once run was {status!r} {rows}, expected only the new claim')
    # ack leaves the backlog
    b.ok('reply', old, 'answer')
    b.ok('ack', old, '--outcome', 'handled')
    status, rows = st_backlog_rows(b.ok('backlog', '--receiver', 'bob'))
    if [r[0] for r in rows] != [new] or not status.startswith('1 previously claimed message remains'):
        st_fail(f'after the ack the backlog was {status!r} {rows}')
    # an invalid file is skipped, not fatal
    b.put('bob', '20260101T000000000000Z-alice-garbage', b'not a message\n', state='read')
    if st_backlog_rows(b.ok('backlog', '--receiver', 'bob'))[1][0][0] != new:
        st_fail('backlog did not skip an invalid file')

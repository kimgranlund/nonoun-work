import datetime
import json
import os
import subprocess
import sys
import time
from messages import NAME_MAX, NAME_RE
from .fixtures import Box, SEND_OK, ST_TS_FMT, st_fail, st_git, st_message, st_send_args


def st_send_fields(r, b, receiver='bob'):
    """The stored fields of the message a successful send run delivered, after checking stdout is just its path."""
    if r.returncode != 0:
        st_fail(f'send exited {r.returncode}: {r.stderr.decode("utf-8", "replace").strip()}')
    path = r.stdout.decode('utf-8').rstrip('\n')
    mid = os.path.basename(path)[:-3]
    if r.stdout.decode('utf-8') != path + '\n' or path != b.path('new', receiver, mid):
        st_fail(f'send printed {r.stdout!r}, expected only the path of a message in new/{receiver}/')
    return b.load('new', receiver, mid)[0]


def case_registry_refuses_unknown(h):
    b = Box(h, local=True)
    b.refused(*st_send_args(*SEND_OK), want='not registered')
    if os.path.lexists(b.mbox):
        st_fail('a send to an unregistered receiver wrote the mailbox')
    b.ok('register', '--name', 'carol', '--harness', 'claude')
    b.refused(*st_send_args(*SEND_OK), want='not registered')  # another name in the registry is not bob
    b.refused('handshake', '--receiver', 'bob', '--sender', 'alice', '--timeout', '1', want='not registered')
    b.ok('register', '--name', 'bob', '--harness', 'human')
    mid, _ = b.send()
    # a reply goes to the original's sender, who is not registered: replies are not gated
    b.ok('reply', mid, 'answer')
    if [m for s, r, m in b.messages() if (s, r) == ('new', 'alice')] == []:
        st_fail('the reply to an unregistered sender was not delivered')
    for flags, want in ((('--harness', 'robot'), 'harness'), (('--harness', 'human', '--ttl', '0d'), '--ttl')):
        b.refused('register', '--name', 'dave', *flags, want=want)


def case_registry_warns_reader_less(h):
    b = Box(h, local=True)
    b.ok('register', '--name', 'bob', '--harness', 'human')
    r = b.run(*st_send_args(*SEND_OK))
    st_send_fields(r, b)
    err = r.stderr.decode('utf-8')
    for want in ('harness human', 'reader none', 'warning', 'no reader'):
        if want not in err:
            st_fail(f'a send to a reader-less receiver printed {err!r} on stderr, missing {want!r}')
    b.ok('register', '--name', 'dave', '--harness', 'codex', '--reader', 'codex-sess-1', '--ttl', '2h')
    r = b.run('send', '--receiver', 'dave', '--sender', 'alice', '--topic', 't', '--follow-up', 'false', 'hi')
    fields = st_send_fields(r, b, 'dave')
    err = r.stderr.decode('utf-8')
    if 'harness codex' not in err or 'reader codex-sess-1' not in err or 'warning' in err:
        st_fail(f'a send to a live receiver printed {err!r} on stderr')
    t0 = datetime.datetime.strptime(fields['send_time'], ST_TS_FMT)
    t1 = datetime.datetime.strptime(fields['expires'], ST_TS_FMT)
    if t1 - t0 != datetime.timedelta(hours=2):
        st_fail(f'the registered 2h expiry gave expires {fields["expires"]} for send_time {fields["send_time"]}')


def case_default_sender(h):
    b = Box(h)
    b.reg('bob')
    repo = os.path.basename(b.repo)
    args = ('send', '--receiver', 'bob', '--topic', 't', '--follow-up', 'false', 'hi')
    for var, value, harness in (('SDLC_HARNESS', 'claude', 'claude'), ('SDLC_HARNESS', 'codex', 'codex'),
                                ('CLAUDECODE', '1', 'claude'), ('CODEX_THREAD_ID', 'abc', 'codex')):
        fields = st_send_fields(b.run(*args, env=dict(h.env, **{var: value})), b)
        if fields['sender'] != f'{repo}-{harness}-factory':
            st_fail(f'with {var}={value} the default sender was {fields["sender"]}, '
                    f'expected {repo}-{harness}-factory')
    fields = st_send_fields(b.run('send', '--receiver', 'bob', '--sender', 'factory', '--topic', 't',
                                  '--follow-up', 'false', 'hi', env=dict(h.env, SDLC_HARNESS='claude')), b)
    if fields['sender'] != 'factory':
        st_fail(f'--sender factory was stored as {fields["sender"]}')
    b.refused(*args, want='--sender')  # no flag and no detectable harness: no guess
    wt = h.fresh('linked')
    st_git(['worktree', 'add', '-q', '--detach', wt, 'HEAD'], b.repo, h.env)
    r = b.run(*args, cwd=wt, env=dict(h.env, SDLC_HARNESS='codex'))
    if st_send_fields(r, b)['sender'] != f'{repo}-codex-factory':
        st_fail('a send from a linked worktree named the worktree, not the main checkout, as the repo')
    home = h.fresh('x' * 60)  # --root DIR: the mailbox is DIR/messages and the repo is DIR's name
    os.mkdir(home)
    env = dict(h.env, SDLC_HARNESS='claude')
    for cmd in (('register', '--name', 'bob', '--harness', 'human'), args):
        r = b.run('--root', home, *cmd, env=env)
        if r.returncode != 0:
            st_fail(f'--root {cmd[0]} exited {r.returncode}: {r.stderr.decode("utf-8", "replace").strip()}')
    sender = [ln for ln in b.run('--root', home, 'list', env=env).stdout.decode('utf-8').splitlines()][0].split('\t')[3]
    if len(sender) > NAME_MAX or not sender.endswith('-claude-factory') or NAME_RE.fullmatch(sender) is None:
        st_fail(f'a long repo name gave the sender {sender!r}')


def case_default_sender_registered(h):
    b = Box(h)
    b.ok('register', '--name', 'bob', '--harness', 'codex', '--reader', 'codex-sess-1')
    b.ok('register', '--name', 'carol', '--harness', 'claude', '--reader', 'claude-sess-1')
    repo = os.path.basename(b.repo)
    me = f'{repo}-claude-factory'
    env = dict(h.env, SDLC_HARNESS='claude')
    args = ('send', '--receiver', 'bob', '--topic', 't', '--follow-up', 'true', 'hi')
    for _ in range(2):
        r = b.run(*args, env=env)
        if r.returncode != 0:
            st_fail(f'default-sender send exited {r.returncode}: {r.stderr.decode("utf-8", "replace").strip()}')
    out = b.ok('list', '--receivers')
    if sum(1 for ln in out.splitlines() if ln.split('\t')[0] == me) != 1:
        st_fail(f'the default sender is not listed exactly once after two sends: {out!r}')
    row = [ln.split('\t') for ln in out.splitlines() if ln.split('\t')[0] == me][0]
    if row[2] != 'claude' or row[4] != 'claude-sess-1':
        st_fail(f'the default sender did not take the repo factory reader: {row}')
    new = os.path.join(b.mbox, 'new', 'bob')
    mid = sorted(os.listdir(new))[0][:-3]
    b.ok('reply', mid, 'yes')
    if not os.listdir(os.path.join(b.mbox, 'new', me)):
        st_fail('a reply to a default-sender message did not land in the sender mailbox')
    if me not in json.loads(open(os.path.join(b.mbox, 'receivers.json')).read())['receivers']:
        st_fail('the reply landed in an unregistered mailbox')
    b.ok('send', '--receiver', 'bob', '--sender', 'zed', '--topic', 't', '--follow-up', 'false', 'hi')
    if 'zed' in json.loads(open(os.path.join(b.mbox, 'receivers.json')).read())['receivers']:
        st_fail('an explicit --sender was registered')


def case_handshake(h):
    b = Box(h)
    b.ok('register', '--name', 'bob', '--harness', 'claude', '--reader', 'sess-1')
    reg0 = b.snap()['./receivers.json']
    # no reader: nothing claims the ping
    r = b.run('handshake', '--receiver', 'bob', '--sender', 'alice', '--timeout', '2', '--interval', '1')
    out = r.stdout.decode('utf-8')
    if r.returncode != 3 or not out.startswith('no reader') or 'reader alive' in out:
        st_fail(f'a handshake nobody claims exited {r.returncode} and printed {out!r}, expected exit 3 and no reader')
    ping = [m for s, rcv, m in b.messages(('new',)) if rcv == 'bob']
    if len(ping) != 1:
        st_fail(f'expected the unclaimed ping in new/bob/, found {ping}')
    fields, body = b.load('new', 'bob', ping[0])
    nonce = fields['topic'].split(' ')[-1]
    if not fields['topic'].startswith('handshake ') or len(nonce) < 8 or nonce not in out or nonce.encode() not in body:
        st_fail(f'the ping carries topic {fields["topic"]!r} and the report {out!r}: no matching nonce')
    if b.snap()['./receivers.json'] != reg0:
        st_fail('a handshake with no reader changed last_seen')
    # reader alive: a reader claims the ping while the handshake waits
    p = subprocess.Popen([sys.executable, h.me, 'handshake', '--receiver', 'bob', '--sender', 'alice', '--timeout',
                          '10', '--interval', '1'], cwd=b.repo, env=h.env, stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        time.sleep(1.5)
        pings = [m for s, rcv, m in b.messages(('new',)) if rcv == 'bob']
        if len(pings) != 2:
            st_fail(f'expected two pings in new/bob/ while the second handshake waits, found {pings}')
        b.ok('read', max(pings), '--receiver', 'bob')
        try:
            out, err = p.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            st_fail('a claimed handshake did not finish within 10 s')
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
    out = out.decode('utf-8')
    if p.returncode != 0 or not out.startswith('reader alive') or 'no reader' in out:
        st_fail(f'a handshake claimed by a reader exited {p.returncode} and printed {out!r}: '
                f'{err.decode("utf-8", "replace").strip()}')
    if b.snap()['./receivers.json'] == reg0:
        st_fail('a successful handshake did not refresh last_seen')
    for bad in (('--timeout', '0'), ('--timeout', '601'), ('--interval', '0')):
        b.refused('handshake', '--receiver', 'bob', '--sender', 'alice', *bad, want=bad[0])


def case_receivers_and_orphans(h):
    b = Box(h, local=True)
    b.reg('bob', 'claude', 'sess-1')
    b.reg('carol', 'human')
    b.send(receiver='bob')
    b.send(receiver='carol')
    orphan = '20260101T000000000000Z-alice-hand'
    b.put('badge', orphan, st_message(receiver='badge'))
    rows = [ln.split('\t') for ln in b.ok('list', '--receivers').splitlines()]
    got = {r[0]: r for r in rows}
    if sorted(got) != ['badge', 'bob', 'carol']:
        st_fail(f'list --receivers named {sorted(got)}, expected badge, bob, carol')
    if [got[n][1] for n in ('badge', 'bob', 'carol')] != ['orphaned', 'live', 'no-reader']:
        st_fail(f'list --receivers statuses were {[got[n][1] for n in ("badge", "bob", "carol")]}')
    if got['bob'][2:5] != ['claude', os.path.basename(b.repo), 'sess-1'] or got['bob'][6:] != ['1', '0']:
        st_fail(f'the bob row is {got["bob"]}')
    if got['badge'][6:] != ['1', '0']:
        st_fail(f'the badge row is {got["badge"]}')
    b.refused('list', '--receivers', '--state', 'new', want='--receivers')
    before = b.snap()
    r = b.run('expire')
    if r.returncode != 0 or r.stdout or b'orphaned mailbox badge' not in r.stderr or b'orphaned mailbox bob' in r.stderr:
        st_fail(f'expire without --orphans exited {r.returncode}, stdout {r.stdout!r}, stderr {r.stderr!r}')
    if b.snap() != before:
        st_fail('expire without --orphans moved something')
    out = b.ok('expire', '--orphans')
    if out != b.path('done', 'badge', orphan) + '\n':
        st_fail(f'expire --orphans printed {out!r}, expected the done path of the badge message')
    b.only(orphan, 'done', 'badge')
    if b.load('done', 'badge', orphan)[0].get('outcome') != 'orphaned, no registered receiver':
        st_fail('the closed orphan has no orphaned outcome')
    if len([m for s, r, m in b.messages(('new',)) if r in ('bob', 'carol')]) != 2:
        st_fail('expire --orphans touched a registered receiver')
    if any(ln.startswith('badge\t') for ln in b.ok('list', '--receivers').splitlines()):
        st_fail('a closed orphan is still listed')
    with open(os.path.join(b.mbox, 'receivers.json'), 'w', encoding='utf-8') as f:
        f.write('{"receivers": {"bob": {"harness": "robot"}}}')
    b.refused('list', '--receivers', want='receivers.json')
    b.refused('expire', '--orphans', want='receivers.json')

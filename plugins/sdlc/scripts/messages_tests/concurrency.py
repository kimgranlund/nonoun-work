import os
import subprocess
import sys
import time
from .fixtures import Box, ST_TS, st_fail, st_git


def st_readers(h, b, mid, env, n):
    """Start n `read <mid> --receiver bob` subprocesses in box b, back to back."""
    return [subprocess.Popen([sys.executable, h.me, 'read', mid, '--receiver', 'bob'], cwd=b.repo, env=env,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            for _ in range(n)]


def st_finish(procs):
    """Wait for every reader and return [(exit code, stderr)]; kill any reader still running."""
    results = []
    try:
        for p in procs:
            _, err = p.communicate(timeout=30)
            results.append((p.returncode, err.decode('utf-8', 'replace').strip()))
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
                p.wait()
    return results


def st_race(h, claim_mode=None):
    """The race check: two `read`s of one message held at the claim barrier together. Returns a verdict.

    First a probe: a lone reader of another message is held at the barrier inside its claim, and
    nothing else runs, so that message must still sit only in new/; a claim that copies it into
    read/ before the barrier (a torn claim) is not atomic. The harness then adds the second barrier
    entry itself to release the reader. Then the race: two readers of one message start back to back
    and both wait at the barrier before either claims. The verdict is ok when the probe saw no torn
    claim, exactly one racer exits 0, the other exits 1 with `already claimed`, both reached the
    barrier, and the message ends only in read/ with a read_time and nothing in new/ or done/.
    Returns a dict: ok, winners, torn (the probe saw a torn claim), split (a racer was refused
    because the message sat in two folders at once), reason.
    """
    env = dict(h.env)
    if claim_mode is not None:
        env['SDLC_MESSAGES_TEST_CLAIM'] = claim_mode
    problems = []

    b = Box(h)
    probe_id, _ = b.send(topic='probe')
    gate = h.fresh('barrier')
    os.mkdir(gate)
    procs, held = st_readers(h, b, probe_id, dict(env, SDLC_MESSAGES_TEST_BARRIER=gate), 1), None
    try:
        deadline = time.monotonic() + 10
        while not os.listdir(gate) and procs[0].poll() is None and time.monotonic() < deadline:
            time.sleep(0.001)
        if os.listdir(gate):
            held = [(s, r) for s, r, m in b.messages() if m == probe_id]
        open(os.path.join(gate, 'harness'), 'w').close()
    finally:
        probe = st_finish(procs)
    torn = held is not None and held != [('new', 'bob')]
    if held is None:
        problems.append('a lone reader never reached the claim barrier')
    elif torn:
        problems.append(f'while a reader was held inside its claim the message sat in {held}, '
                        'expected only new/bob/: the claim is not atomic')
    if probe[0][0] != 0 or [(s, r) for s, r, m in b.messages() if m == probe_id] != [('read', 'bob')]:
        problems.append(f'the released lone reader exited {probe[0][0]} ({probe[0][1]!r}) and left the '
                        f'message in {b.messages()}')

    b = Box(h)
    mid, _ = b.send(topic='race')
    gate = h.fresh('barrier')
    os.mkdir(gate)
    results = st_finish(st_readers(h, b, mid, dict(env, SDLC_MESSAGES_TEST_BARRIER=gate), 2))
    winners = sum(1 for code, _ in results if code == 0)
    split = any('more than one folder' in err for _, err in results)
    if winners != 1:
        problems.append(f'{winners} racers exited 0, expected exactly one: {results}')
    for code, err in results:
        if code != 0 and (code != 1 or 'already claimed' not in err):
            problems.append(f'a losing racer exited {code} with {err!r}, expected 1 and already claimed')
    if len(os.listdir(gate)) != 2:
        problems.append('the two racers did not both reach the claim barrier')
    if b.messages() != [('read', 'bob', mid)]:
        problems.append(f'after the race the mailbox holds {b.messages()}, expected only read/bob/{mid}')
    leftovers = [os.path.join(d, n) for s in ('new', 'done') for d, _, ns in os.walk(os.path.join(b.mbox, s))
                 for n in ns if not (d == os.path.join(b.mbox, s) and n in ('AGENTS.md', 'CLAUDE.md'))]
    if leftovers:
        problems.append(f'files left in new/ or done/: {leftovers}')
    if ('read', 'bob', mid) in b.messages() and \
            ST_TS.fullmatch(b.load('read', 'bob', mid)[0].get('read_time', '')) is None:
        problems.append('the claimed message has no read_time')
    return {'ok': not problems, 'winners': winners, 'torn': torn, 'split': split, 'reason': '; '.join(problems)}


def case_race(h):
    verdict = st_race(h)
    if not verdict['ok']:
        st_fail(verdict['reason'])


def case_race_control(h):
    verdict = st_race(h, 'copy-delete')
    if verdict['ok']:
        st_fail('the race check passed a non-atomic copy-delete claim')
    if not verdict['torn']:
        st_fail(f'the probe did not see the copy-delete claim torn across new/ and read/: {verdict["reason"]}')
    # Two winners is the expected failure. When scheduling delays the second racer past the first
    # one's copy, it sees the message in two folders at once and is refused instead: still the
    # non-atomic claim caught, never a pass.
    if verdict['winners'] != 2 and not verdict['split']:
        st_fail(f'expected the non-atomic claim to make two winners: {verdict["reason"]}')


def case_worktree(h):
    b = Box(h)
    wt = h.fresh('linked')
    st_git(['worktree', 'add', '-q', '--detach', wt, 'HEAD'], b.repo, h.env)
    b.reg('bob')
    out = b.ok('send', '--receiver', 'bob', '--sender', 'alice', '--topic', 'wt', '--follow-up', 'false', 'hi',
               cwd=wt)
    path = out.rstrip('\n')
    if os.path.dirname(path) != os.path.join(b.mbox, 'new', 'bob') or not os.path.isfile(path):
        st_fail(f'a send from the linked worktree wrote {path}, not the main checkout mailbox')
    if not os.path.isfile(os.path.join(b.mbox, 'AGENTS.md')):
        st_fail('a send from the linked worktree did not write AGENTS.md into the main checkout mailbox')
    if os.path.lexists(os.path.join(wt, '.sdlc')):
        st_fail('the linked worktree has its own .sdlc after a send')
    for cwd in (wt, b.repo):
        got = b.ok('count', '--receiver', 'bob', cwd=cwd)
        if got != '1\n':
            st_fail(f'count from {cwd} printed {got!r}, expected 1')
    if os.path.lexists(os.path.join(wt, '.sdlc')):
        st_fail('the linked worktree has its own .sdlc')

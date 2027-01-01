import datetime
import os
from messages import __file__ as SCRIPT
from .fixtures import Box, ST_TS_FMT, SelftestFail, st_fail, st_message, st_now


# T-0369: the messenger loop in agents/messenger.md, modelled against the real CLI. The model stands in for the
# agent, so the case also binds the model to the agent text; the live round trip is the regression evidence for the
# host. A transcript event is (turn, kind, to, text, at): kind SendMessage reaches the parent, kind text never does.
ST_PARENT = 'main'
ST_DELIVER_WITHIN = 10  # seconds from the claim's read_time to the parent-visible SendMessage


class StTranscript:
    def __init__(self):
        self.events = []

    def send_message(self, turn, to, text):
        self.events.append((turn, 'SendMessage', to, text, st_now()))

    def assistant_text(self, turn, text):
        self.events.append((turn, 'text', None, text, st_now()))


def st_poll(b, tx, harness, parent, mode, ping_to=None, rounds=3, yield_after_empty=2):
    """One messenger run. mode persistent delivers each batch by SendMessage and loops in the same turn;
    text-only narrates each batch as assistant text (the maison defect); one-shot delivers then ends the turn."""
    turn, empty = 1, 0
    tx.send_message(turn, ping_to or parent, f'messenger up, harness {harness}')
    b.ok('backlog', '--receiver', harness, '--once')
    for n in range(1, rounds + 1):
        if st_poll.between:
            st_poll.between(n)
        r = b.run('wait', '--receiver', harness, '--timeout', '1', '--interval', '1')
        if r.returncode == 3:
            empty += 1
            if empty >= yield_after_empty:
                return turn
            continue
        empty = 0
        ids = [ln.split('\t', 1)[0] for ln in r.stdout.decode('utf-8').splitlines()]
        lines = []
        for mid in ids:
            b.ok('read', mid, '--receiver', harness)
            lines.append(f'claimed {mid} read/{harness}/{mid}.md | notified: SendMessage sent | handled: unknown')
        report = f'{len(ids)} new messages; 0 previously claimed messages remain unacknowledged.\n' + '\n'.join(lines)
        if mode == 'text-only':
            tx.assistant_text(turn, report)
        else:
            tx.send_message(turn, parent, report)
        if mode == 'one-shot':
            return turn
    return turn


st_poll.between = None


def st_assert_delivered(b, tx, harness, parent, ids):
    """The parent transcript shows the startup ping at the parent address and every id, each by SendMessage to
    the parent within ST_DELIVER_WITHIN seconds of its claim, all in one turn."""
    if not tx.events or tx.events[0][1:3] != ('SendMessage', parent) or 'messenger up' not in tx.events[0][3]:
        st_fail(f'the first event is not a startup ping to {parent!r}: {tx.events[:1]}')
    turns = set()
    for mid in ids:
        got = [e for e in tx.events if e[1] == 'SendMessage' and e[2] == parent and mid in e[3]
               and f'read/{harness}/{mid}.md' in e[3]]
        if not got:
            st_fail(f'the parent never received {mid} by SendMessage; events: {[e[1] for e in tx.events]}')
        fields, _ = b.load('read', harness, mid)
        late = (datetime.datetime.strptime(got[0][4], ST_TS_FMT)
                - datetime.datetime.strptime(fields['read_time'], ST_TS_FMT)).total_seconds()
        if not 0 <= late <= ST_DELIVER_WITHIN:
            st_fail(f'{mid} reached the parent {late:.1f} s after its claim, limit {ST_DELIVER_WITHIN} s')
        turns.add(got[0][0])
    if len(turns) != 1:
        st_fail(f'the messages reached the parent in turns {sorted(turns)}, expected one turn')


def st_must_flag(label, fn):
    try:
        fn()
    except SelftestFail:
        return
    st_fail(f'negative control not flagged: {label}')


def case_messenger_delivery(h):
    here = os.path.dirname(os.path.realpath(SCRIPT))
    try:
        with open(os.path.join(here, '..', 'agents', 'messenger.md'), encoding='utf-8') as f:
            text = f.read()
    except FileNotFoundError:
        text = None
    if text is not None:  # the model above is only evidence while the agent text still says the same
        for want in ('Parent: <address>', 'messenger up', 'SendMessage', 'same turn', 'yielding;'):
            if want not in text:
                st_fail(f'agents/messenger.md no longer says {want!r}, which this model relies on')

    def fresh():
        b = Box(h)
        b.reg('claude', 'claude', 'sess-1')
        b.put('claude', '20260101T000000000000Z-alice-first',
              st_message(receiver='claude', send_time='2026-01-01T00:00:00.000000Z', topic='first'))
        return b

    def second(b):  # a reply 13 s after the first message, arriving while the poller is looping
        def between(n):
            if n == 2:
                b.put('claude', '20260101T000013000000Z-alice-second',
                      st_message(receiver='claude', send_time='2026-01-01T00:00:13.000000Z', topic='second'))
        st_poll.between = between

    ids = ['20260101T000000000000Z-alice-first', '20260101T000013000000Z-alice-second']
    try:
        # persistent: both messages 13 s apart reach the parent by SendMessage, in one turn
        b, tx = fresh(), StTranscript()
        second(b)
        st_poll(b, tx, 'claude', ST_PARENT, 'persistent')
        st_assert_delivered(b, tx, 'claude', ST_PARENT, ids)
        # negative controls, each observed failing
        b, tx = fresh(), StTranscript()
        second(b)
        st_poll(b, tx, 'claude', ST_PARENT, 'text-only')
        st_must_flag('a poller that only writes assistant text', lambda: st_assert_delivered(b, tx, 'claude', ST_PARENT, ids))
        b, tx = fresh(), StTranscript()
        second(b)
        st_poll(b, tx, 'claude', ST_PARENT, 'one-shot')
        st_must_flag('a one-shot poller misses the second message',
                     lambda: st_assert_delivered(b, tx, 'claude', ST_PARENT, ids))
        st_poll.between(2)  # the second message lands after the one-shot turn ended: nobody is polling
        if [m for _, _, m in b.messages(('new',))] != [ids[1]]:
            st_fail('the one-shot control should leave the second message unread in new/claude/')
        b, tx = fresh(), StTranscript()
        second(b)
        st_poll(b, tx, 'claude', ST_PARENT, 'persistent', ping_to='team-lead')
        st_must_flag('a startup ping to a different parent address',
                     lambda: st_assert_delivered(b, tx, 'claude', ST_PARENT, ids))
    finally:
        st_poll.between = None

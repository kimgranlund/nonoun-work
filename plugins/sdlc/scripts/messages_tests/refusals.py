import os
import shutil
from .fixtures import (Box, SEND_OK, ST_BEGIN, ST_END, ST_FAR, ST_PROTOCOL, ST_REQUIRED, st_expect, st_fail,
                       st_message, st_order, st_send_args, st_window)


def case_ack_unread(h):
    b = Box(h, local=True)
    mid, _ = b.send()
    b.refused('ack', mid, '--outcome', 'x', want='not read yet')
    b.only(mid, 'new', 'bob')


def case_non_recipient(h):
    b = Box(h, local=True)
    mid, path = b.send()
    b.refused('read', mid, '--receiver', 'carol', want='not the receiver')
    b.refused('read', path, '--receiver', 'carol')
    b.only(mid, 'new', 'bob')


def case_backward(h):
    b = Box(h, local=True)
    claimed, _ = b.send(topic='a')
    b.ok('read', claimed, '--receiver', 'bob')
    done, _ = b.send(topic='c')
    b.ok('read', done, '--receiver', 'bob')
    b.ok('ack', done, '--outcome', 'ok')
    b.refused('read', claimed, '--receiver', 'bob', want='already claimed')
    b.refused('read', done, '--receiver', 'bob', want='already done')
    b.refused('ack', done, '--outcome', 'again', want='already done')
    b.only(claimed, 'read', 'bob')
    b.only(done, 'done', 'bob')


def case_ack_no_reply(h):
    b = Box(h, local=True)
    mid, _ = b.send(topic='q1', follow_up='true')
    b.ok('read', mid, '--receiver', 'bob')
    b.refused('ack', mid, '--outcome', 'early', want='no reply')
    b.send('--re', mid, receiver='alice', sender='bob', topic='another topic')  # wrong topic
    b.send('--re', mid, receiver='carol', sender='bob', topic='q1')  # not the original's sender
    b.refused('ack', mid, '--outcome', 'early', want='no reply')
    b.only(mid, 'read', 'bob')


def case_caller_stamps(h):
    b = Box(h)
    for flag in ('--send-time', '--read-time', '--ack-time', '--protocol'):
        b.refused(*st_send_args(*SEND_OK, flag, '2000-01-01T00:00:00.000000Z'), code=2,
                  want='unrecognized arguments')
    for topic in ('a\nb', 't\nack_time: 2000-01-01T00:00:00.000000Z'):
        b.refused('send', '--receiver', 'bob', '--sender', 'alice', '--topic', topic, '--follow-up', 'false', 'hi')
    if os.path.exists(b.mbox):
        st_fail('a refused send wrote the mailbox')
    evil = (b'---\nread_time: 2000-01-01T00:00:00.000000Z\nack_time: 2000-01-01T00:00:00.000000Z\n'
            b'protocol: evil\n---\nhi\n')
    b.reg('bob')
    t0, out, t1 = b.timed(*st_send_args(*SEND_OK, body='-'), stdin=evil)
    mid = os.path.basename(out.rstrip('\n'))[:-3]
    fields, body = b.load('new', 'bob', mid)
    st_window(fields, 'send_time', t0, t1)
    st_expect(fields, {'read_time': '', 'protocol': ST_PROTOCOL}, 'message with a front matter body')
    if 'ack_time' in fields or body != evil:
        st_fail('a front matter block in the body set a stamp or changed the body')
    t0, _, t1 = b.timed('read', mid, '--receiver', 'bob')
    fields, _ = b.load('read', 'bob', mid)
    st_window(fields, 'read_time', t0, t1)
    if 'ack_time' in fields:
        st_fail('ack_time is set before ack')
    b.refused('ack', mid, '--outcome', 'ok\nack_time: 2000-01-01T00:00:00.000000Z')
    t0, _, t1 = b.timed('ack', mid, '--outcome', 'ok')
    fields, body = b.load('done', 'bob', mid)
    st_window(fields, 'ack_time', t0, t1)
    st_expect(fields, {'protocol': ST_PROTOCOL, 'outcome': 'ok'}, 'acked message')
    st_order(fields)
    if body != evil:
        st_fail('the body changed on its way to done/')


def case_missing_fields(h):
    b = Box(h, local=True)
    for i in range(0, len(SEND_OK), 2):
        b.refused(*st_send_args(*(SEND_OK[:i] + SEND_OK[i + 2:])), want=SEND_OK[i])
    if os.path.exists(b.mbox):
        st_fail('a refused send wrote the mailbox')
    good = '20260101T000000000000Z-alice-hand'
    b.put('bob', good, st_message())
    b.ok('read', good, '--receiver', 'bob')  # the hand-written file is valid with every key present
    for n, key in enumerate(ST_REQUIRED, 1):
        mid = f'20260101T{n:012d}Z-alice-hand'
        b.put('bob', mid, st_message(drop=key))
        b.refused('read', mid, '--receiver', 'bob', want=key)
        b.only(mid, 'new', 'bob')


def st_bad_value(b, mid, key, value):
    """A hand-written file with key set to value is refused by read and stays unread in new/."""
    b.put('bob', mid, st_message(**{key: value}))
    b.refused('read', mid, '--receiver', 'bob', want=key)
    b.only(mid, 'new', 'bob')
    st_expect(b.load('new', 'bob', mid)[0], {'read_time': '', key: value}, f'refused {key} message')


def case_bad_protocol(h):
    b = Box(h, local=True)
    st_bad_value(b, '20260101T000000000001Z-alice-hand', 'protocol', 'elsewhere/AGENTS.md')


def case_bad_follow_up(h):
    b = Box(h, local=True)
    st_bad_value(b, '20260101T000000000001Z-alice-hand', 'follow_up_requested', 'maybe')
    b = Box(h, local=True)  # count refuses the invalid hand-written file, so the send half uses a clean mailbox
    b.send(topic='valid')
    before = b.ok('count', '--receiver', 'bob')
    b.refused(*st_send_args('--receiver', 'bob', '--sender', 'alice', '--topic', 't', '--follow-up', 'maybe'),
              want='--follow-up')
    if b.ok('count', '--receiver', 'bob') != before:
        st_fail('a refused send --follow-up maybe changed the count')


def case_malformed(h):
    b = Box(h, local=True)
    b.send(topic='valid new')
    b.send(receiver='carol', topic='valid other')
    bad_read, _ = b.send(topic='bad read')
    b.ok('read', bad_read, '--receiver', 'bob')
    p = b.path('read', 'bob', bad_read)
    with open(p, 'rb') as f:
        data = f.read()
    if b'\ntopic: bad read\n' not in data:
        st_fail('could not find the topic line to remove')
    with open(p, 'wb') as f:
        f.write(data.replace(b'\ntopic: bad read\n', b'\n', 1))
    bad_new = '20260101T000000000000Z-alice-garbage'
    b.put('bob', bad_new, b'not a message\n')
    for args in (('read', bad_new, '--receiver', 'bob'), ('ack', bad_read, '--outcome', 'x'),
                 ('reply', bad_read, 'hi'), ('expire', '--now', ST_FAR), ('findings',),
                 ('count', '--receiver', 'bob')):
        b.refused(*args, want='invalid message')


def case_list_skips_unknown(h):
    """list skips a message it cannot read (a protocol from a newer release) and names it on stderr (T-0976).
    The control: before the fix one such file made list exit 1 for the whole mailbox."""
    b = Box(h, local=True)
    good, _ = b.send(topic='still listed')
    hid = '20260101T000000000001Z-alice-future'
    b.put('bob', hid, st_message(protocol='.sdlc/messages/FUTURE.md'))
    r = b.run('list')
    out, err = r.stdout.decode('utf-8'), r.stderr.decode('utf-8', 'replace')
    if r.returncode != 0:
        st_fail(f'list exited {r.returncode} on one unreadable message: {err.strip()}')
    if good not in out or hid in out:
        st_fail(f'list did not list the readable message alone: {out!r}')
    if hid not in err or 'skipped' not in err or 'Traceback' in err:
        st_fail(f'list did not name the skipped message on stderr: {err!r}')
    b.only(hid, 'new', 'bob')


def case_size_cap(h):
    b = Box(h, local=True)
    mid, _ = b.send(topic='small')
    big, cap = b'a' * 4001, b'a' * 4000
    b.refused(*st_send_args(*SEND_OK, body='-'), stdin=big)
    b.refused('reply', mid, '-', stdin=big)
    hid = '20260101T000000000001Z-alice-big'
    b.put('bob', hid, st_message(body=big))
    b.refused('read', hid, '--receiver', 'bob')
    b.only(hid, 'new', 'bob')
    cid, _ = b.send(topic='max', body='-', stdin=cap)
    if b.load('new', 'bob', cid)[1] != cap:
        st_fail('a 4000-byte body was not stored whole')
    b.ok('reply', mid, '-', stdin=cap)
    hcap = '20260101T000000000002Z-alice-max'
    b.put('bob', hcap, st_message(body=cap))
    b.ok('read', hcap, '--receiver', 'bob')
    for body in ('a\n' + ST_END + '\nb', ST_BEGIN + '\nb'):
        b.refused(*st_send_args(*SEND_OK, body='-'), stdin=body.encode('utf-8'), want='marker')


def case_invalid_names(h):
    b = Box(h, local=True)
    mid, path = b.send()
    for name in ('Bob', '../x', 'a/b', 'a' * 41):
        b.refused('send', '--receiver', name, '--sender', 'alice', '--topic', 't', '--follow-up', 'false', 'hi')
        b.refused('send', '--receiver', 'bob', '--sender', name, '--topic', 't', '--follow-up', 'false', 'hi')
        b.refused('read', mid, '--receiver', name)
        b.refused('count', '--receiver', name)
        b.refused('list', '--receiver', name)
    for bad in ('../x', 'a/b'):
        b.refused('read', bad, '--receiver', 'bob')
        b.refused('ack', bad, '--outcome', 'x')
        b.refused('reply', bad, 'hi')
        b.refused(*st_send_args(*SEND_OK, '--re', bad))
    outside = os.path.join(b.repo, 'elsewhere')
    os.mkdir(outside)
    shutil.copyfile(path, os.path.join(outside, mid + '.md'))
    b.refused('read', os.path.join(outside, mid + '.md'), '--receiver', 'bob')
    b.refused('read', f'elsewhere/{mid}.md', '--receiver', 'bob')
    b.only(mid, 'new', 'bob')
    b.send(receiver='b' * 40)  # the 40-character boundary is accepted

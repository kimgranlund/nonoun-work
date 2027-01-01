import os
from .fixtures import (Box, ST_BEGIN, ST_END, ST_ID, ST_PROTOCOL, ST_TS, st_after, st_expect, st_fail, st_order,
                       st_window)


def case_create(h):
    b = Box(h)
    b.reg('bob')
    t0, out, t1 = b.timed('send', '--receiver', 'bob', '--sender', 'alice', '--topic', 'Hello there',
                          '--follow-up', 'false', 'hi')
    path = out.rstrip('\n')
    mid = os.path.basename(path)[:-3]
    if out != path + '\n' or ST_ID.fullmatch(mid) is None or not mid.endswith('-alice-hello-there'):
        st_fail(f'send printed {out!r}, not one path to a <ts>-alice-hello-there.md file')
    if path != b.path('new', 'bob', mid):
        st_fail(f'send printed {path}, expected {b.path("new", "bob", mid)}')
    b.only(mid, 'new', 'bob')
    fields, body = b.load('new', 'bob', mid)
    st_window(fields, 'send_time', t0, t1)
    st_expect(fields, {'read_time': '', 'protocol': ST_PROTOCOL, 'sender': 'alice', 'receiver': 'bob',
                       'topic': 'Hello there', 'follow_up_requested': 'false'}, 'created message')
    if 'ack_time' in fields:
        st_fail('send wrote an ack_time')
    if body != b'hi':
        st_fail(f'stored body is {body!r}, expected b"hi"')


def case_new_to_read(h):
    b = Box(h)
    mid, _ = b.send(body='first line\nsecond line')
    if b.load('new', 'bob', mid)[0].get('read_time') != '':
        st_fail('read_time is set before read')
    t0, out, t1 = b.timed('read', mid, '--receiver', 'bob')
    b.only(mid, 'read', 'bob')
    fields, _ = b.load('read', 'bob', mid)
    st_window(fields, 'read_time', t0, t1)
    st_order(fields)
    if 'ack_time' in fields:
        st_fail('read wrote an ack_time')
    lines = out.split('\n')
    if ST_BEGIN not in lines or ST_END not in lines:
        st_fail('read did not print both data markers')
    i, j = lines.index(ST_BEGIN), lines.index(ST_END)
    if lines[i + 1:j] != ['first line', 'second line']:
        st_fail(f'read printed {lines[i + 1:j]} between the markers, expected the body')
    if f'read_time: {fields["read_time"]}' not in lines[:i]:
        st_fail('read did not print the stamped read_time')


def case_read_to_done(h):
    b = Box(h)
    mid, _ = b.send()
    b.ok('read', mid, '--receiver', 'bob')
    if 'ack_time' in b.load('read', 'bob', mid)[0]:
        st_fail('ack_time is set before ack')
    t0, out, t1 = b.timed('ack', mid, '--outcome', 'handled')
    if out != b.path('done', 'bob', mid) + '\n':
        st_fail(f'ack printed {out!r}, expected the done path')
    b.only(mid, 'done', 'bob')
    fields, _ = b.load('done', 'bob', mid)
    st_window(fields, 'ack_time', t0, t1)
    st_expect(fields, {'outcome': 'handled'}, 'acked message')
    if not fields.get('read_time'):
        st_fail('ack lost read_time')
    st_order(fields)


def case_follow_up(h):
    b = Box(h)
    mid, _ = b.send(topic='q1', follow_up='true')
    b.ok('read', mid, '--receiver', 'bob')
    b.refused('ack', mid, '--outcome', 'early', want='no reply')
    b.only(mid, 'read', 'bob')
    t0, out, t1 = b.timed('reply', mid, 'the answer')
    rpath = out.rstrip('\n')
    rid = os.path.basename(rpath)[:-3]
    if rpath != b.path('new', 'alice', rid):
        st_fail(f'reply printed {out!r}, expected a path in new/alice/')
    b.only(rid, 'new', 'alice')
    reply, rbody = b.load('new', 'alice', rid)
    st_window(reply, 'send_time', t0, t1)
    st_expect(reply, {'re': mid, 'topic': 'q1', 'sender': 'bob', 'receiver': 'alice', 'read_time': '',
                      'follow_up_requested': 'false', 'protocol': ST_PROTOCOL}, 'reply')
    if 'kind' in reply or rbody != b'the answer':
        st_fail('reply wrote a kind or changed the body')
    if 'ack_time' in b.load('read', 'bob', mid)[0]:
        st_fail('ack_time is set before ack')
    t0, _, t1 = b.timed('ack', mid, '--outcome', 'answered')
    b.only(mid, 'done', 'bob')
    fields, _ = b.load('done', 'bob', mid)
    st_window(fields, 'ack_time', t0, t1)
    st_expect(fields, {'outcome': 'answered'}, 'acked message')
    st_order(fields)


def case_new_expired(h):
    b = Box(h, local=True)
    mid, _ = b.send(topic='late')
    fields, _ = b.load('new', 'bob', mid)
    if ST_TS.fullmatch(fields.get('expires', '')) is None:
        st_fail(f'send wrote expires {fields.get("expires")!r}')
    out = b.ok('expire', '--now', fields['send_time'])
    if out:
        st_fail(f'expire before expires printed {out!r}')
    b.only(mid, 'new', 'bob')
    out = b.ok('expire', '--now', st_after(fields['expires']))
    if out != b.path('done', 'bob', mid) + '\n':
        st_fail(f'expire printed {out!r}, expected the done path')
    b.only(mid, 'done', 'bob')
    done, _ = b.load('done', 'bob', mid)
    st_expect(done, {'outcome': 'expired', 'read_time': ''}, 'expired message')
    if 'ack_time' in done:
        st_fail('expiry stamped an ack_time')


def case_read_expired(h):
    b = Box(h, local=True)
    mid, _ = b.send(topic='q two', follow_up='true', body='ping')
    b.ok('read', mid, '--receiver', 'bob')
    fields, _ = b.load('read', 'bob', mid)
    out = b.ok('expire', '--now', st_after(fields['expires']))
    b.only(mid, 'done', 'bob')
    done, _ = b.load('done', 'bob', mid)
    st_expect(done, {'outcome': 'expired, no reply', 'read_time': fields['read_time']}, 'expired message')
    if 'ack_time' in done:
        st_fail('expiry stamped an ack_time')
    notices = [m for s, r, m in b.messages() if (s, r) == ('new', 'alice')]
    if len(notices) != 1 or len(b.messages()) != 2:
        st_fail(f'expected one notice in new/alice/ and nothing else, found {b.messages()}')
    notice, nbody = b.load('new', 'alice', notices[0])
    st_expect(notice, {'kind': 'ack', 're': mid, 'topic': 'q two', 'sender': 'bob', 'receiver': 'alice',
                       'follow_up_requested': 'false'}, 'notice')
    if nbody != b'expired, no reply':
        st_fail(f'notice body is {nbody!r}')
    if out != b.path('done', 'bob', mid) + '\n' + b.path('new', 'alice', notices[0]) + '\n':
        st_fail(f'expire printed {out!r}, expected the done path then the notice path')
    b = Box(h, local=True)
    mid, _ = b.send(topic='q three', follow_up='true', body='ping')
    b.ok('read', mid, '--receiver', 'bob')
    rid = os.path.basename(b.ok('reply', mid, 'answer').rstrip('\n'))[:-3]
    fields, _ = b.load('read', 'bob', mid)
    out = b.ok('expire', '--now', st_after(fields['expires']))
    b.only(mid, 'done', 'bob')
    st_expect(b.load('done', 'bob', mid)[0], {'outcome': 'expired'}, 'expired message with a reply')
    if sorted(b.messages()) != sorted([('done', 'bob', mid), ('new', 'alice', rid)]):
        st_fail(f'expiry with a reply present sent a notice: {b.messages()}')
    if out != b.path('done', 'bob', mid) + '\n':
        st_fail(f'expire printed {out!r}, expected only the done path')

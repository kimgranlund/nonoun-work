from .fixtures import Box, st_fail


FINDING_A = 'finding: F-1\nwhere: src/a.py:12\nrepro: run a\nworked-around: no\nblocking: yes\n\nProse after the blank line.'
FINDING_B = 'blocking: no\nfinding: F-2\nwhere: src/b.py:3'


def case_findings(h):
    b = Box(h, local=True)
    b.reg('alice')
    fixed, _ = b.send(topic='finding F-1', body=FINDING_A)
    still_open, _ = b.send(topic='finding F-2', body=FINDING_B)
    b.send(topic='finding F-3', body='a finding written as prose only')  # no shape: ignored
    b.send(topic='plain', body='finding: F-4')  # topic does not start `finding `: ignored
    b.send(receiver='carol', sender='dave', topic='finding F-5', body='finding: F-5')  # neither alice nor bob
    b.ok('read', fixed, '--receiver', 'bob')
    b.ok('reply', fixed, 'fixed-in: abc1234\nThe parser now trims.')
    b.ok('reply', still_open, 'thanks, looking')  # no reply shape: the finding stays open
    before = b.snap()
    out = b.ok('findings', '--receiver', 'bob')
    rows = [ln.split('\t') for ln in out.splitlines()]
    want = [['F-1', 'src/a.py:12', 'yes', 'fixed-in abc1234', 'alice'], ['F-2', 'src/b.py:3', 'no', 'open', 'alice']]
    if rows != want:
        st_fail(f'findings printed {rows}, expected {want}')
    if 'run a' in out or 'Prose' in out or 'parser now' in out:
        st_fail('findings printed body prose')
    if b.snap() != before:
        st_fail('findings changed the mailbox: a message moved between new, read and done, or a file was written')
    every = [ln.split('\t')[0] for ln in b.ok('findings').splitlines()]
    if every != ['F-1', 'F-2', 'F-5']:
        st_fail(f'findings with no --receiver listed {every}, expected F-1, F-2, F-5')
    b.refused('send', '--receiver', 'bob', '--sender', 'alice', '--topic', 'finding F-6', '--follow-up', 'false',
              '--kind', 'finding', 'finding: F-6', want='--kind must be one of')
    b.refused('findings', '--receiver', 'Bad Name')

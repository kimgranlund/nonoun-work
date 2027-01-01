import os
import re
import shlex
import shutil
import subprocess
from messages import LAUNCHER_NAME, STATES, entry_files, is_regular, protocol_of, protocol_on_disk, short
from .fixtures import (Box, Harness, SEND_OK, ST_PROTOCOL, SelftestFail, st_after, st_expect, st_fail, st_order,
                       st_send_args)


ST_HEADINGS = ['# Mailbox', '## Handle a message you were given', '## Send', '## Read', '## Findings', '## Reply',
               '## Ack', '## Expire', '## Receivers', '## Activate a worker', '## Messenger', '## Host limits', '## Trust']
ST_STAGE_FILES = ('new/AGENTS.md', 'read/AGENTS.md', 'done/AGENTS.md')
ST_ENTRY_FILES = ('.gitignore', 'AGENTS.md', 'CLAUDE.md', 'messages-run.py', 'new/AGENTS.md', 'new/CLAUDE.md', 'read/AGENTS.md',
                  'read/CLAUDE.md', 'done/AGENTS.md', 'done/CLAUDE.md')


def st_entries(b):
    """The ten entry files' bytes by mailbox-relative path; a missing one fails the case."""
    got = {}
    for rel in ST_ENTRY_FILES:
        p = os.path.join(b.mbox, rel)
        if not is_regular(p):
            st_fail(f'entry file {rel} is missing')
        with open(p, 'rb') as f:
            got[rel] = f.read()
    return got


def st_commands(text):
    """Every code span in text that starts with `python3 `, in order."""
    return [x for x in re.findall(r'`([^`]+)`', text) if x.startswith('python3 ')]


def st_section(text, heading):
    if '\n' + heading + '\n' not in '\n' + text:
        st_fail(f'no {heading!r} section')
    return text.split(heading, 1)[1].split('\n## ', 1)[0]


def case_entry_written(h):
    b = Box(h, local=True)
    b.send()
    got = st_entries(b)
    for rel, data in got.items():
        if rel.endswith('CLAUDE.md') and data != b'@AGENTS.md\n':
            st_fail(f'{rel} is {data!r}, expected the @AGENTS.md import')
    if got['.gitignore'] != b'*\n':
        st_fail(f'.gitignore is {got[".gitignore"]!r}, expected *')
    root = got['AGENTS.md'].decode('utf-8')
    heads = [ln for ln in root.splitlines() if ln.startswith('#')]
    if heads != ST_HEADINGS:
        st_fail(f'AGENTS.md headings are {heads}, expected {ST_HEADINGS}')
    if '{{' in root:
        st_fail('AGENTS.md still holds a {{ placeholder')
    script = '".sdlc/messages/messages-run.py"'
    if script not in root:
        st_fail(f'AGENTS.md does not name {script}')
    if got['messages-run.py'] == b'' or repr(os.path.dirname(h.me)).encode() not in got['messages-run.py']:
        st_fail('the launcher does not record this script folder')
    for rel in ST_STAGE_FILES:
        text = got[rel].decode('utf-8')
        if not text.endswith('\n') or len(text.splitlines()) != 3:
            st_fail(f'{rel} is not three newline-terminated lines: {text!r}')
        if '../AGENTS.md' not in text:
            st_fail(f'{rel} does not name ../AGENTS.md')


ST_CONTEXT_PROTOCOL = '.sdlc/messages/CONTEXT.md'
ST_DECLARED_FILES = ('.gitignore', 'CONTEXT.md', 'AGENTS.md', 'CLAUDE.md', 'messages-run.py', 'new/CONTEXT.md',
                     'read/CONTEXT.md', 'done/CONTEXT.md')
ST_FOLDER_CONTRACTS = '## Folder contracts\n\n- CONTEXT.md\n'
UNDECLARED_FORM = 'undeclared mailbox'
DECLARED_FORM = 'declared mailbox'


def st_declare(repo, section=ST_FOLDER_CONTRACTS):
    """Write <repo>/docs/layout.md holding section (the folder-contract declaration by default)."""
    os.makedirs(os.path.join(repo, 'docs'), exist_ok=True)
    with open(os.path.join(repo, 'docs', 'layout.md'), 'w', encoding='utf-8') as f:
        f.write('# Layout\n\n' + section)


def st_read(path):
    with open(path, 'rb') as f:
        return f.read()


def case_entry_forms(h):
    """T-0926: an undeclared mailbox (no docs/layout.md, or a layout listing CONTEXT.md outside `## Folder contracts`)
    keeps the ten legacy files and stamps the AGENTS.md protocol. Once the repo declares folder contracts, a send
    stamps the CONTEXT.md protocol and writes CONTEXT.md, the stage CONTEXT.md files and the forwarding AGENTS.md;
    the old message's bytes never change, it still reads and acks, and the legacy stage pair stays untouched."""
    b = Box(h, local=True)
    st_declare(b.repo, '## Homes\n\n- CONTEXT.md\n\n## Folder contracts\n')  # CONTEXT.md listed, not declared
    old, old_path = b.send(topic='before the move')
    if b.load('new', 'bob', old)[0]['protocol'] != ST_PROTOCOL:
        st_fail(f'{UNDECLARED_FORM}: the message protocol is {b.load("new", "bob", old)[0]["protocol"]!r}')
    if os.path.lexists(os.path.join(b.mbox, 'CONTEXT.md')):
        st_fail(f'{UNDECLARED_FORM}: a send wrote CONTEXT.md')
    legacy = st_entries(b)
    old_bytes = st_read(old_path)
    st_declare(b.repo)
    new, new_path = b.send(topic='after the move')
    if b.load('new', 'bob', new)[0]['protocol'] != ST_CONTEXT_PROTOCOL:
        st_fail(f'{DECLARED_FORM}: the new message protocol is {b.load("new", "bob", new)[0]["protocol"]!r}')
    if st_read(old_path) != old_bytes:
        st_fail(f'{DECLARED_FORM}: the old message was rewritten')
    got = {}
    for rel in ST_DECLARED_FILES:
        if not is_regular(os.path.join(b.mbox, rel)):
            st_fail(f'{DECLARED_FORM}: entry file {rel} is missing')
        got[rel] = st_read(os.path.join(b.mbox, rel))
    for rel in ('new/CLAUDE.md', 'read/CLAUDE.md', 'done/CLAUDE.md', 'new/AGENTS.md', 'read/AGENTS.md',
                'done/AGENTS.md'):
        if st_read(os.path.join(b.mbox, rel)) != legacy[rel]:
            st_fail(f'{DECLARED_FORM}: the legacy {rel} was rewritten or deleted')
    text = got['CONTEXT.md'].decode('utf-8')
    heads = [ln for ln in text.splitlines() if ln.startswith('#')]
    if heads != ST_HEADINGS or '{{' in text or '".sdlc/messages/messages-run.py"' not in text:
        st_fail(f'{DECLARED_FORM}: CONTEXT.md headings are {heads}, or it holds a placeholder or no launcher')
    for needle in ('`new/CONTEXT.md`', 'the forwarder `AGENTS.md`', 'names `.sdlc/messages/AGENTS.md`, which forwards'):
        if needle not in text:
            st_fail(f'{DECLARED_FORM}: CONTEXT.md does not hold {needle!r}')
    if '`new/AGENTS.md`' in text:
        st_fail(f'{DECLARED_FORM}: CONTEXT.md still names the legacy stage files')
    fwd = got['AGENTS.md'].decode('utf-8')
    if ('[`CONTEXT.md`](CONTEXT.md)' not in fwd or ST_PROTOCOL not in fwd or ST_CONTEXT_PROTOCOL not in fwd
            or '## ' in fwd or fwd == legacy['AGENTS.md'].decode('utf-8')):
        st_fail(f'{DECLARED_FORM}: AGENTS.md is not the forwarder: {short(fwd, 200)}')
    if got['CLAUDE.md'] != b'@AGENTS.md\n' or got['.gitignore'] != b'*\n':
        st_fail(f'{DECLARED_FORM}: CLAUDE.md or .gitignore changed: {got["CLAUDE.md"]!r} {got[".gitignore"]!r}')
    for state in STATES:
        stage = got[state + '/CONTEXT.md'].decode('utf-8')
        if len(stage.splitlines()) != 3 or '`../CONTEXT.md`' not in stage or 'AGENTS.md' in stage:
            st_fail(f'{DECLARED_FORM}: {state}/CONTEXT.md is not the three-line stage file naming ../CONTEXT.md')
    b.ok('read', old, '--receiver', 'bob')
    b.ok('ack', old, '--outcome', 'handled after the move')
    if b.load('done', 'bob', old)[0]['protocol'] != ST_PROTOCOL:
        st_fail(f'{DECLARED_FORM}: the old message protocol changed when it moved to done/')
    b.ok('read', new, '--receiver', 'bob')
    rid = os.path.basename(b.ok('reply', new, 'answer').rstrip('\n'))[:-3]
    if b.load('new', 'alice', rid)[0]['protocol'] != ST_CONTEXT_PROTOCOL:
        st_fail(f'{DECLARED_FORM}: a reply in a declared repo is not stamped {ST_CONTEXT_PROTOCOL}')


def case_entry_forms_typed(h):
    """T-0996: in a typed repo (the layout also declares `## Typed folder files`) a send writes CONTEXT.md, the stage
    CONTEXT.md files, .gitignore and the launcher, with no forwarder AGENTS.md and no CLAUDE.md, and stamps the
    CONTEXT.md protocol; an old message stamped .sdlc/messages/AGENTS.md is still read and acked."""
    b = Box(h, local=True)
    old, _ = b.send(topic='before typed')
    for rel in ('AGENTS.md', 'CLAUDE.md'):
        os.remove(os.path.join(b.mbox, rel))
    st_declare(b.repo, ST_FOLDER_CONTRACTS + '\n## Typed folder files\n\n- INDEX.md\n- INSTRUCTIONS.md\n- CONTRIBUTING.md\n')
    new, _ = b.send(topic='typed')
    if b.load('new', 'bob', new)[0]['protocol'] != ST_CONTEXT_PROTOCOL:
        st_fail(f'typed mailbox: the new message protocol is {b.load("new", "bob", new)[0]["protocol"]!r}')
    for rel in ('AGENTS.md', 'CLAUDE.md'):
        if os.path.lexists(os.path.join(b.mbox, rel)):
            st_fail(f'typed mailbox: a send wrote {rel}')
    names = sorted(rel for rel, _ in entry_files(b.mbox))
    want = sorted(['.gitignore', 'CONTEXT.md', LAUNCHER_NAME] + [os.path.join(st, 'CONTEXT.md') for st in STATES])
    if names != want:
        st_fail(f'typed mailbox: entry files are {names}, expected {want}')
    text = st_read(os.path.join(b.mbox, 'CONTEXT.md')).decode('utf-8')
    if 'forwarder' in text or 'names `.sdlc/messages/AGENTS.md`: follow this file for it' not in text:
        st_fail('typed mailbox: CONTEXT.md still names a forwarder or does not say how an old protocol: value reads')
    b.ok('read', old, '--receiver', 'bob')
    b.ok('ack', old, '--outcome', 'handled in a typed repo')
    if b.load('done', 'bob', old)[0]['protocol'] != ST_PROTOCOL:
        st_fail('typed mailbox: the old message protocol changed when it moved to done/')


def case_expire_declared_late(h):
    """T-0930: in a repo declared after its mailbox exists, expire (which writes no entry files) stamps its notice
    with the legacy protocol while <mailbox>/CONTEXT.md is absent, and the CONTEXT.md protocol once a send wrote it.
    The control: protocol_of alone (the declaration) would stamp CONTEXT.md before the file exists."""
    b = Box(h, local=True)
    mid, _ = b.send(topic='late declare', follow_up='true', body='ping')
    b.ok('read', mid, '--receiver', 'bob')
    fields, _ = b.load('read', 'bob', mid)
    st_declare(b.repo)
    if os.path.lexists(os.path.join(b.mbox, 'CONTEXT.md')):
        st_fail('the fixture already holds CONTEXT.md before any declared send')
    if protocol_of(b.mbox) != ST_CONTEXT_PROTOCOL:
        st_fail('control: protocol_of does not follow the declaration, so this case cannot tell the two apart')
    b.ok('expire', '--now', st_after(fields['expires']))
    notices = [m for s, r, m in b.messages() if (s, r) == ('new', 'alice')]
    got = b.load('new', 'alice', notices[0])[0]['protocol'] if len(notices) == 1 else None
    if got != ST_PROTOCOL:
        st_fail(f'an expire notice before CONTEXT.md exists is stamped {got!r}, expected {ST_PROTOCOL}')
    if protocol_on_disk(b.mbox) != ST_PROTOCOL:
        st_fail('protocol_on_disk names CONTEXT.md before the file exists')
    b.send(topic='writes the declared entries')
    if protocol_on_disk(b.mbox) != ST_CONTEXT_PROTOCOL:
        st_fail('protocol_on_disk does not name CONTEXT.md once a declared send wrote it')


def case_entry_forms_control(h):
    """T-0926 negative controls: a copy that always reads the repo as declared fails the undeclared check, and one
    that never does fails the declared check."""
    anchor = '\nif __name__ == ' + "'__main__':\n"
    with open(h.me, encoding='utf-8') as f:
        src = f.read()
    if src.count(anchor) != 1:
        st_fail(f'the main guard occurs {src.count(anchor)} times in {h.me}, expected once')
    for value, want in (('True', UNDECLARED_FORM), ('False', DECLARED_FORM)):
        d = h.fresh('declared-' + value.lower())
        os.mkdir(d)
        copy = os.path.join(d, 'messages.py')
        with open(copy, 'w', encoding='utf-8') as f:
            f.write(src.replace(anchor, f'\n\ndef declared(folder):\n    return {value}\n\n' + anchor))
        shutil.copy(os.path.join(os.path.dirname(h.me), 'roots.py'), d)
        t2 = h.fresh('declared-harness')
        os.mkdir(t2)
        h2 = Harness(t2)
        h2.me = copy
        try:
            case_entry_forms(h2)
        except SelftestFail as e:
            if not str(e).startswith(want):
                st_fail(f'the declared={value} copy failed another check first: {e}')
        else:
            st_fail(f'the entry-forms check passed a copy whose declared() is always {value}')


def case_entry_refreshed(h):
    b = Box(h, local=True)
    b.send()
    first = st_entries(b)
    with open(os.path.join(b.mbox, 'new', 'AGENTS.md'), 'ab') as f:
        f.write(b'edited by hand\n')
    os.unlink(os.path.join(b.mbox, 'read', 'CLAUDE.md'))
    os.unlink(os.path.join(b.mbox, '.gitignore'))
    b.send(topic='again')
    again = st_entries(b)
    for rel in ST_ENTRY_FILES:
        if again[rel] != first[rel]:
            st_fail(f'{rel} after the next send differs from what the first send wrote')


def case_entry_root_forms(h):
    """T-0612: a send with an absolute --root, run from another folder, writes the entry files a send with the relative
    root writes, so a tracked mailbox does not change and the launcher is named by its repo-relative path."""
    rel, absolute, elsewhere = Box(h), Box(h), h.fresh('elsewhere')
    os.mkdir(elsewhere)
    send = ('send', '--receiver', 'bob', '--sender', 'alice', '--topic', 't', '--follow-up', 'false', 'hi')
    for b in (rel, absolute):
        b.reg('bob')
    rel.ok('--root', '.sdlc', *send)
    absolute.ok('--root', os.path.join(absolute.repo, '.sdlc'), *send, cwd=elsewhere)
    want = '"' + '.sdlc/messages/messages-run.py' + '"'
    first, second = st_entries(rel), st_entries(absolute)
    if want not in first['AGENTS.md'].decode('utf-8'):
        st_fail(f'the relative-root send does not name {want} in AGENTS.md')
    for name in ST_ENTRY_FILES:
        if first[name] != second[name]:
            st_fail(f'{name} differs between a send with the relative root and a send with the absolute root')


def case_entry_refused(h):
    b = Box(h, local=True)
    b.refused('send', '--receiver', 'Bad_Name', '--sender', 'alice', '--topic', 't', '--follow-up', 'false', 'hi',
              want='--receiver')
    b.refused(*st_send_args(*SEND_OK, body='-'), stdin=b'x' * 4001, want='4000-byte cap')
    if os.path.lexists(b.mbox):
        st_fail('a refused send wrote the mailbox')


def case_entry_parses(h):
    b = Box(h)
    b.send()
    seen = set()
    for rel in ('AGENTS.md',) + ST_STAGE_FILES:
        with open(os.path.join(b.mbox, rel), encoding='utf-8') as f:
            text = f.read()
        for cmd in st_commands(text):
            argv = shlex.split(cmd)
            if len(argv) < 3 or not argv[1].endswith('/messages-run.py'):
                continue
            r = subprocess.run(argv[:3] + ['--help'], cwd=b.repo, env=h.env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
            if r.returncode != 0:
                st_fail(f'{rel}: {" ".join(argv[:3])} --help exited {r.returncode}')
            usage = r.stdout.decode('utf-8')
            for tok in argv[3:]:
                if tok.startswith('--') and tok not in usage:
                    st_fail(f'{rel}: {cmd!r} uses {tok}, which {argv[2]} --help does not list')
            seen.add(argv[2])
    want = {'send', 'list', 'read', 'ack', 'reply', 'expire', 'count', 'wait', 'backlog', 'findings', 'register',
            'handshake',
            'activate', 'status', 'beat', 'renew', 'watch', 'release'}
    if seen != want:
        st_fail(f'the entry files run {sorted(seen)}, expected {sorted(want)}')


def st_scripted(h, with_reply):
    """Run the three `Handle a message you were given` commands as written, filled in for one message."""
    b = Box(h)
    mid, path = b.send(topic='scripted', follow_up='true')
    with open(os.path.join(b.mbox, 'AGENTS.md'), encoding='utf-8') as f:
        steps = st_commands(st_section(f.read(), '## Handle a message you were given'))
    if len(steps) != 3:
        st_fail(f'the handle section has {len(steps)} commands, expected 3')
    fill = {'<path>': shlex.quote(path), '<receiver>': 'bob', '<id>': mid, '<reply text>': 'scripted answer',
            '<outcome line>': 'handled'}
    codes = []
    for i, step in enumerate(steps):
        if i == 1 and not with_reply:
            continue
        for k, v in fill.items():
            step = step.replace(k, v)
        r = subprocess.run(shlex.split(step), cwd=b.repo, env=h.env, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        codes.append((step, r.returncode, r.stderr.decode('utf-8', 'replace').strip()))
    return b, mid, codes


def case_entry_scripted(h):
    b, mid, codes = st_scripted(h, True)
    for step, code, err in codes:
        if code != 0:
            st_fail(f'{step!r} exited {code}: {err}')
    b.only(mid, 'done', 'bob')
    fields, _ = b.load('done', 'bob', mid)
    for k in ('send_time', 'read_time', 'ack_time'):
        if not fields.get(k):
            st_fail(f'the acked message has no {k}')
    st_order(fields)
    replies = [m for s, r, m in b.messages() if (s, r) == ('new', 'alice')]
    if len(replies) != 1:
        st_fail(f'expected one reply in new/alice/, found {replies}')
    st_expect(b.load('new', 'alice', replies[0])[0], {'re': mid, 'topic': 'scripted'}, 'reply')


def case_entry_scripted_no_reply(h):
    b, mid, codes = st_scripted(h, False)
    if [c for _, c, _ in codes] != [0, 1]:
        st_fail(f'expected the claim to exit 0 and the ack to exit 1, got {codes}')
    b.only(mid, 'read', 'bob')

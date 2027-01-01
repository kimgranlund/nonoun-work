import pathlib
import tempfile
from .fixtures import run_main
from steps import ticket_verifier


def selftest(check):
    # (v) The verifier level of a solo ticket (T-0356): L2 by default, L3 only on the named conditions.
    def v_text(size='L2', title='x', goal='g', criteria=(), tail=''):
        front = f'---\nid: T-0001\ntitle: "{title}"\nsize: {size}\n---\n\n' if size is not None else ''
        crit = ''.join(f'- [ ] {c}\n' for c in criteria)
        return f'{front}## Goal\n{goal}\n\n## Acceptance criteria\n{crit}\n## Context\n{tail}\n'

    def v_level(text):
        return ticket_verifier(text)[0]

    check('(v) negative control: an L1 or L2 ticket with plain criteria gets verifier L2',
          v_level(v_text('L1', criteria=['`true` exits 0'])) == 'L2' and v_level(v_text('L2', criteria=['`true` exits 0'])) == 'L2')
    check('(v) negative control: an unsized ticket and a size L3 ticket get verifier L2',
          v_level(v_text(None)) == 'L2' and v_level(v_text('L3')) == 'L2')
    check('(v) negative control: exactly one, security, or label outside the Goal, title, and criteria, and verifier: L3 inside a sentence, do not raise it',
          v_level(v_text(criteria=['exactly one file changes'], tail='a label, a security note, verifier: L3 in prose')) == 'L2')
    check('(v) positive control: a line that is only verifier: L3 raises it, wherever it sits',
          v_level(v_text(tail='verifier: L3')) == 'L3')
    check('(v) positive control: size L4 and size L5 get verifier L3',
          v_level(v_text('L4')) == 'L3' and v_level(v_text('L5')) == 'L3')
    check('(v) positive control: a title starting Merge gets verifier L3; one that only contains merge does not',
          v_level(v_text(title='Merge lane x')) == 'L3' and v_level(v_text(title='Do not merge lane x')) == 'L2')
    check('(v) positive control: the word security in the title or the Goal gets verifier L3',
          v_level(v_text(title='Security review of hooks')) == 'L3' and v_level(v_text(goal='close a security hole')) == 'L3')
    check('(v) positive control: a criterion that pins an exact label or string gets verifier L3',
          v_level(v_text(criteria=['the exact label reads `cost`'])) == 'L3'
          and v_level(v_text(criteria=['the text matches verbatim'])) == 'L3'
          and v_level(v_text(criteria=['the cost_basis label is `x`'])) == 'L3')
    check('(v) a label word in a plain bullet outside the criteria checkboxes does not raise it',
          v_level(v_text(tail='- the label is shown')) == 'L2')
    with tempfile.TemporaryDirectory() as vtmp:
        vd = pathlib.Path(vtmp)
        (vd / 'handoff.md').write_text(v_text('L2', criteria=['`true` exits 0']), encoding='utf-8')
        rc, out, err = run_main(['verifier-level', str(vd)])
        rc2, _, err2 = run_main(['verifier-level', str(vd / 'nope')])
        check('(v) verifier-level prints the level, a reason, and the handoff read; writes no file; a dir with no handoff.md exits 1',
              rc == 0 and err == '' and out.splitlines()[0] == 'L2' and out.splitlines()[1].startswith('reason: ')
              and out.splitlines()[2] == f'read: {vd / "handoff.md"}' and sorted(x.name for x in vd.iterdir()) == ['handoff.md']
              and rc2 == 1 and 'no handoff.md' in err2)

#!/usr/bin/env python3
"""Runnable rollback, recovery and retry proof for references/rollback-retry.md (T-1128).

Usage:
  rollback_proof.py                  run every case; exit 0 when each verdict is what the reference states
  rollback_proof.py --no-cleanup     the failing control: cleanup returns without deleting, so the
                                     midway state check goes red and the run exits 1

Simulated and synthetic. The document is an in-memory list of objects; nothing here touches an
editor, and native Undo is outside what this run demonstrates. Standard library only, deterministic.

The item is the canonical badge-01 (plan-verification pipeline fidelity rubric): a 120 x 32 frame
with a fill and three children, an editable outline, one editable text layer `label` reading `NEW`
and a placement of the existing asset star.svg. Importing it creates four objects (frame, outline,
label, placement) and then commits by selecting the frame. The fill is a property and the asset is
not a new object.

The baseline is a full deep copy of the document (ids, order, names, content, parents, asset
references, assets, selection) taken before the import. Every state check compares the whole
document with that copy, so it does not reuse the cleanup's notion of what the attempt owns.
"""
import copy
import sys


class Injected(Exception):
    """A fault the proof injects."""


class ImportFailed(Exception):
    def __init__(self, report, cause):
        super().__init__(report)
        self.report = report
        self.cause = cause


def seed():
    """The fixture: five user-owned objects ids 1 to 5, `logo` selected, the asset star.svg."""
    return {
        'next_id': 6,
        'assets': {'star.svg': {'sha256': 'synthetic-star-0001'}},
        'objects': [
            {'id': 1, 'name': 'note', 'kind': 'text', 'parent': None, 'attempt': None, 'content': 'Draft'},
            {'id': 2, 'name': 'logo', 'kind': 'path', 'parent': None, 'attempt': None, 'content': 'M0 0h24v24H0z'},
            # Same name as the item, owned by the user: name matching is not ownership.
            {'id': 3, 'name': 'badge-01', 'kind': 'frame', 'parent': None, 'attempt': None, 'content': 'user copy'},
            # The other two consumers of the shared asset.
            {'id': 4, 'name': 'rating-star', 'kind': 'placement', 'parent': None, 'attempt': None, 'ref': 'star.svg'},
            {'id': 5, 'name': 'footer-star', 'kind': 'placement', 'parent': None, 'attempt': None, 'ref': 'star.svg'},
        ],
        'selection': ['logo'],
    }


class Doc:
    """The document API the import calls. `faults` maps an operation to the call number that raises."""

    def __init__(self, state, faults=None):
        self.state = state
        self.faults = dict(faults or {})
        self.calls = {'create': 0, 'delete': 0, 'select': 0}

    def _tick(self, op):
        self.calls[op] += 1
        if self.faults.get(op) == self.calls[op]:
            raise Injected('%s %d failed' % (op, self.calls[op]))

    def create(self, obj):
        self._tick('create')
        obj = dict(obj, id=self.state['next_id'])
        self.state['next_id'] += 1
        self.state['objects'].append(obj)
        return obj['id']

    def delete(self, oid):
        self._tick('delete')
        self.state['objects'] = [o for o in self.state['objects'] if o['id'] != oid]

    def select(self, names):
        # The selection changes first; a commit fault raises after it changed.
        self.state['selection'] = list(names)
        self._tick('select')


def import_badge(doc, attempt, cleanup=True):
    """Import badge-01 under `attempt`; on failure remove this attempt's objects and restore the selection."""
    prior_selection = list(doc.state['selection'])
    created = []
    plan = [
        {'name': 'badge-01', 'kind': 'frame', 'item': 'badge-01', 'size': [120, 32], 'fill': '#FFD400'},
        {'name': 'outline', 'kind': 'path', 'editable': True, 'content': 'M2 2h116v28H2z'},
        {'name': 'label', 'kind': 'text', 'editable': True, 'content': 'NEW'},
        {'name': 'star', 'kind': 'placement', 'ref': 'star.svg'},
    ]
    step = 'create'
    try:
        for i, spec in enumerate(plan, 1):
            step = 'create %d of %d' % (i, len(plan))
            parent = created[0][0] if created and spec['kind'] != 'frame' else None
            oid = doc.create(dict(spec, parent=parent, attempt=attempt))
            created.append((oid, spec['name']))
        step = 'commit (select)'
        doc.select([created[0][1]])
        return created[0][0]
    except Injected as exc:
        removed = 0
        if cleanup:
            for oid, _name in created:
                try:
                    doc.delete(oid)
                    removed += 1
                except Injected:
                    break
        doc.state['selection'] = prior_selection
        left = [o for o in doc.state['objects'] if o['attempt'] == attempt]
        if not cleanup:
            summary = 'Cleanup disabled.'
        elif left:
            summary = 'Cleanup removed %d of %d objects; %d remains: %s.' % (
                removed, len(created), len(left),
                ', '.join('`%s` (id %d, attempt %s)' % (o['name'], o['id'], attempt) for o in left))
        else:
            summary = 'Rolled back %d of %d objects.' % (removed, len(created))
        report = 'Import failed at %s. %s Selection restored to %s.' % (
            step, summary, ', '.join(prior_selection))
        if left:
            report += ' Recovery: run "Remove leftovers from attempt %s", or delete layer id %s.' % (
                attempt, ', '.join(str(o['id']) for o in left))
        raise ImportFailed(report, exc)


def remove_leftovers(state, attempt):
    """The recovery action the report names."""
    state['objects'] = [o for o in state['objects'] if o['attempt'] != attempt]


def diff(baseline, state):
    """Whole-document differences, independent of attempt ids."""
    out = []
    b = {o['id']: o for o in baseline['objects']}
    s = {o['id']: o for o in state['objects']}
    for oid in sorted(set(s) - set(b)):
        out.append('extra object id %d (%s, attempt %s)' % (oid, s[oid]['name'], s[oid].get('attempt')))
    for oid in sorted(set(b) - set(s)):
        out.append('missing object id %d (%s)' % (oid, b[oid]['name']))
    for oid in sorted(set(b) & set(s)):
        if b[oid] != s[oid]:
            out.append('object id %d changed' % oid)
    order_b = [o['id'] for o in baseline['objects']]
    order_s = [o['id'] for o in state['objects'] if o['id'] in b]
    if order_b != order_s:
        out.append('order %s != %s' % (order_s, order_b))
    if state['selection'] != baseline['selection']:
        out.append('selection %s != %s' % (state['selection'], baseline['selection']))
    if state['assets'] != baseline['assets']:
        out.append('assets changed')
    return out


def consumers(state, asset):
    return sorted(o['id'] for o in state['objects'] if o.get('ref') == asset)


def boundary(name, faults, cleanup=True):
    """One failure boundary in a fresh copy: (error-only verdict, state differences, report)."""
    baseline = seed()
    state = copy.deepcopy(baseline)
    try:
        import_badge(Doc(state, faults), 'a1', cleanup=cleanup)
        return False, ['no error raised'], ''
    except ImportFailed as exc:
        return isinstance(exc.cause, Injected), diff(baseline, state), exc.report


def main(argv):
    cleanup = '--no-cleanup' not in argv
    failures = []
    print('rollback_proof: simulated in-memory document; native Undo is not exercised')

    cases = [('Before the first write', {'create': 1}),
             ('Midway', {'create': 3}),
             ('During commit', {'select': 1})]
    for name, faults in cases:
        error_seen, differences, report = boundary(name, faults, cleanup)
        ok = error_seen and not differences
        print('%s: %s (error %s; state %s)' % (name, 'PASS' if ok else 'FAIL',
              'seen' if error_seen else 'missing', 'equals baseline' if not differences else '; '.join(differences)))
        print('  report: %s' % report)
        if not ok:
            failures.append(name)

    # Cleanup that fails: midway fault, then the second delete throws.
    baseline = seed()
    state = copy.deepcopy(baseline)
    report = ''
    try:
        import_badge(Doc(state, {'create': 3, 'delete': 2}), 'a1', cleanup=cleanup)
    except ImportFailed as exc:
        report = exc.report
    actual_left = [o['id'] for o in state['objects'] if o['attempt'] == 'a1']
    named = sorted(int(t.rstrip(',.')) for t in report.split('delete layer id ')[-1].split()) if 'delete layer id' in report else []
    ok = (bool(report) and 'Rolled back' not in report and named == sorted(actual_left) and actual_left == [7]
          and '`outline` (id 7, attempt a1)' in report and 'Selection restored to logo' in report)
    print('Cleanup that fails: %s (residual ids %s; report names %s)' % ('PASS' if ok else 'FAIL', actual_left, named))
    print('  report: %s' % report)
    if not ok:
        failures.append('Cleanup that fails')

    remove_leftovers(state, 'a1')
    differences = diff(baseline, state)
    ok = not differences
    print('Recovery: %s (state %s)' % ('PASS' if ok else 'FAIL', 'equals baseline' if ok else '; '.join(differences)))
    if not ok:
        failures.append('Recovery')

    frame_id = import_badge(Doc(state), 'a2', cleanup=cleanup)
    frames = [o for o in state['objects'] if o.get('item') == 'badge-01']
    children = sorted((o['kind'], o.get('content', o.get('ref'))) for o in state['objects'] if o['parent'] == frame_id)
    user_now = [o for o in state['objects'] if o['attempt'] is None]
    ok = (len(frames) == 1 and frames[0]['attempt'] == 'a2' and frames[0]['size'] == [120, 32]
          and frames[0]['fill'] and children == [('path', 'M2 2h116v28H2z'), ('placement', 'star.svg'), ('text', 'NEW')]
          and all(o['editable'] for o in state['objects'] if o['parent'] == frame_id and o['kind'] != 'placement')
          and not [o for o in state['objects'] if o['attempt'] == 'a1']
          and user_now == baseline['objects'] and list(state['assets']) == ['star.svg']
          and state['assets'] == baseline['assets'] and consumers(state, 'star.svg')[:2] == [4, 5]
          and len(consumers(state, 'star.svg')) == 3 and state['selection'] == ['badge-01'])
    print('Retry: %s (badge-01 frames %d, attempt %s, children %d, a1 objects %d, star.svg consumers %s, selection %s)' % (
        'PASS' if ok else 'FAIL', len(frames), frames[0]['attempt'] if frames else None, len(children),
        len([o for o in state['objects'] if o['attempt'] == 'a1']), consumers(state, 'star.svg'), state['selection']))
    if not ok:
        failures.append('Retry')

    # Negative control: cleanup disabled on the midway case. The error-only check stays green while
    # the document check goes red on the two orphans.
    error_seen, differences, _ = boundary('Midway', {'create': 3}, cleanup=False)
    orphans = [d for d in differences if d.startswith('extra object')]
    bites = error_seen and orphans == ['extra object id 6 (badge-01, attempt a1)', 'extra object id 7 (outline, attempt a1)']
    print('Negative control (midway, cleanup disabled): error-only %s; state check %s (%s)' % (
        'PASS' if error_seen else 'FAIL', 'FAIL' if differences else 'PASS', '; '.join(differences) or 'no difference'))
    if not bites:
        failures.append('Negative control')

    if failures:
        print('rollback_proof: FAIL: %s' % ', '.join(failures))
        return 1
    print('rollback_proof: all verdicts as stated')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

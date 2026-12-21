"""Task-sensitive check for reads of generated bundles and opaque payloads before the editable source.

Input is a read ledger (see references/generated-reads.md): a cited task intent, artifact evidence
(generator map, release manifest, file metadata) and the ordered returned reads. The check never
opens a path, never executes trace content, and copies no returned content into its report.
"""
import argparse
import json
from pathlib import Path

VERSION = '1.0.0'
DETECTOR = 'generated-read-detour'
DERIVED = ('generated-derivative', 'distribution-artifact', 'fixture', 'opaque-payload', 'historical-reference')
INTENTS = ('source-edit', 'artifact-inspection')
MEASURES = (('returnedBytes', 'returned content'), ('fileBytes', 'file size on disk'),
            ('submittedTokens', 'context submitted to the model'), ('estimatedTokens', 'token estimate'))


def classify(path, artifacts):
    """Classes for one path from explicit evidence only; no filename or size heuristic."""
    classes, basis = set(), []
    for entry in artifacts.get('generatorMap', []):
        if entry.get('output') == path:
            classes.add('generated-derivative'); basis.append('generator map output')
        if path in entry.get('sources', []):
            classes.add('source'); basis.append('generator map source')
    if path in artifacts.get('releaseManifest', []):
        classes.add('distribution-artifact'); basis.append('release manifest')
    meta = artifacts.get('metadata', {}).get(path)
    if meta:
        declared = meta.get('class')
        classes.update([declared] if isinstance(declared, str) else declared or [])
        basis.append('metadata: ' + meta.get('basis', 'unstated'))
    if not classes:
        return {'path': path, 'classes': ['unknown'], 'confidence': 'unknown', 'basis': ['no mapping, manifest or metadata entry']}
    if 'source' in classes and classes & set(DERIVED):
        return {'path': path, 'classes': ['unknown'], 'confidence': 'unknown', 'basis': ['conflicting evidence: ' + '; '.join(basis)]}
    mapped = any(b in ('generator map output', 'generator map source', 'release manifest') for b in basis)
    return {'path': path, 'classes': sorted(classes), 'confidence': 'high' if mapped else 'medium', 'basis': basis}


def intent_of(task):
    """A supplied, cited intent, or None. Missing, conflicting or uncited intent stays unknown."""
    intent, evidence = task.get('intent'), task.get('evidence') or {}
    if isinstance(intent, list):
        intent = intent[0] if len(set(intent)) == 1 else None
    if intent not in INTENTS or not evidence.get('eventId'):
        return None
    return intent


def volume(reads, complete):
    """Sum each measure once per return event. Missing telemetry is null, never zero; clipped records are a lower bound.
    An incomplete ledger measures nothing; zero is reported only for a complete one with no read before the source."""
    if not complete:
        return {key: {'value': None, 'status': 'not-measurable', 'meaning': meaning} for key, meaning in MEASURES}
    unique = list({r['eventId']: r for r in reads}.values())
    out = {}
    for key, meaning in MEASURES:
        values = [r.get(key) for r in unique]
        known = [v for v in values if isinstance(v, (int, float))]
        if not unique:
            out[key] = {'value': 0, 'status': 'observed', 'meaning': meaning}
        elif not known:
            out[key] = {'value': None, 'status': 'unavailable', 'meaning': meaning}
        else:
            partial = len(known) < len(values) or (key == 'returnedBytes' and any(r.get('truncated') for r in unique))
            out[key] = {'value': sum(known), 'status': 'partial-lower-bound' if partial else 'observed', 'meaning': meaning}
    return out


def assess(ledger):
    task, artifacts, reads = ledger.get('task', {}), ledger.get('artifacts', {}), ledger.get('reads', [])
    classes = {r['path']: classify(r['path'], artifacts) for r in reads}
    targets = set(task.get('targets') or [])
    def relevant(r):
        return r['path'] in targets if targets else 'source' in classes[r['path']]['classes']
    first = next((i for i, r in enumerate(reads) if relevant(r)), None)
    before = reads if first is None else reads[:first]
    derived = [r for r in before if set(classes[r['path']]['classes']) & set(DERIVED)]
    intent = intent_of(task)
    findings, kept, gaps = [], [], []
    flag = ledger.get('readsComplete')
    complete = flag is True
    if not complete:
        invalid = flag is not None and flag is not False
        gaps.append({'reason': 'readsComplete is not a literal boolean' if invalid else 'Read ledger is not marked complete up to the first relevant source', 'minimumEvidence': 'Confirm every returned read before the first relevant source is recorded (readsComplete: true).'})
    if intent is None:
        gaps.append({'reason': 'Task intent is missing, conflicting or uncited', 'minimumEvidence': 'Supply one intent (source-edit or artifact-inspection) with the event that states it.'})
    elif intent == 'artifact-inspection':
        kept = [{'eventId': r['eventId'], 'path': r['path'], 'reason': 'The task inspects shipped or generated bytes; reading them is the task.'} for r in reads if set(classes[r['path']]['classes']) & set(DERIVED)]
    elif first is None:
        gaps.append({'reason': 'No relevant source return was observed', 'minimumEvidence': 'Record the return of the edited source, or name it in task.targets.'})
    elif complete and derived:
        mapped = sorted({s for e in artifacts.get('generatorMap', []) if e.get('output') in {r['path'] for r in derived} for s in e.get('sources', [])} & ({reads[first]['path']} | targets))
        findings.append({
            'detector': DETECTOR, 'state': 'needs-review',
            'title': 'Generated or opaque reads returned before the edited source',
            'observation': '%d derived or opaque read(s) were returned before the first relevant source read at event %s.' % (len(derived), reads[first]['eventId']),
            'eventIds': [r['eventId'] for r in derived] + [reads[first]['eventId']],
            'paths': [r['path'] for r in derived],
            'mappedSource': mapped,
            'saferRoute': ('Follow the generator map from %s to %s and read that source first.' % (', '.join(sorted({r['path'] for r in derived})), ', '.join(mapped)) if mapped else 'Name the editable source in the entry guidance so the edit can start there.'),
            'alternatives': ['The derived read checked how the source is shipped', 'The generator map was not available to the agent', 'Unrecorded intent changed mid-task'],
            'qualification': 'Order and class are observed. Waste, necessity and comprehension are not established; a comparison run decides whether the shorter route keeps the task correct.'})
    first_event = reads[first]['eventId'] if first is not None else None
    retrieval = volume(before, complete and first is not None)
    return {'version': VERSION, 'detector': DETECTOR, 'taskId': task.get('id'), 'intent': intent or 'unknown',
            'classifications': list(classes.values()), 'firstRelevantSourceEvent': first_event,
            'retrievalBeforeFirstSource': retrieval, 'findings': findings, 'kept': kept, 'gaps': gaps,
            'truncatedReads': [r['eventId'] for r in reads if r.get('truncated')],
            'limits': ['A return is not understanding, influence or retention.', 'Returned content, file size, submitted context and token estimates are separate measures.', 'No flag is proof of waste; uncertain classes and intents stay unknown.']}


def size_only(ledger, threshold):
    """Control rule: flag every read whose file size passes a threshold, ignoring task and class."""
    return [r['eventId'] for r in ledger.get('reads', []) if (r.get('fileBytes') or 0) >= threshold]


def compare(before, after):
    """Compare a recorded run with a replay over the same task, revision and correctness check."""
    keys = ('taskId', 'revision', 'checkId')
    held = {k: (before.get(k), after.get(k)) for k in keys}
    if any(a != b or a is None for a, b in held.values()):
        return {'comparable': False, 'reason': 'Task, revision and correctness check must match and be recorded.', 'held': held}
    side = lambda run: {'returnedBytesBeforeSource': assess(run['ledger'])['retrievalBeforeFirstSource']['returnedBytes'], 'checkResult': run.get('checkResult')}
    b, a = side(before), side(after)
    return {'comparable': True, 'held': {k: v[0] for k, v in held.items()}, 'recorded': b, 'replay': a,
            'correctnessPreserved': b['checkResult'] == a['checkResult'] == 'pass',
            'note': 'Check results are recorded by the runs, not measured here.'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--data', type=Path, required=True, help='read ledger JSON')
    p.add_argument('--compare', type=Path, help='a second run record ({taskId, revision, checkId, checkResult, ledger}); --data is then the first run record')
    a = p.parse_args()
    data = json.loads(a.data.read_text())
    print(json.dumps(compare(data, json.loads(a.compare.read_text())) if a.compare else assess(data), indent=2))

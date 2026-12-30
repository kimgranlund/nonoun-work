"""Count a council's blind replies and match its joint proposals, on any host. No model calls.

  council_check.py outcomes < packet.json  # each blind reply's outcome, retries, the count, third voters
  council_check.py claims < packet.json    # anonymous claims with opaque ids, and the ownership map
  council_check.py chair < round.json      # checked anonymous Chair input for Claude Code
  council_check.py joints < round.json     # the state of each joint proposal
  council_check.py collector -- <command>  # does a project's own collector agree with `outcomes`?
  council_check.py selftest

A packet is the blind input of check-brand-council/references/codex.md with each critic's verbatim
`report`. Add `contested`, two handles, to list who may cast the third verdict. For `chair`, provide participants, claims and replies by handle (null for UNMEASURED).
A joint round is
{"participants": ..., "ownership": ..., "replies": {handle: deliberation reply}}, with an optional
`scope`. `collector` sends synthetic packets to a project's command, as described in
check-brand-council/references/council-check.md. The rules live in council-rules:
references/blind-fanout-mechanics.md (outcomes) and references/two-phase-model.md (joint findings).
`council_codex.py` uses the same functions.
"""
import argparse
import json
from pathlib import Path
import random
import re
import subprocess
import sys

TIERS = ('Critical', 'Major', 'Minor', 'Noise')
FINDINGS, CLEAN, ABSTAINED, FAILED = 'findings', 'clean pass', 'abstention', 'failed'
CORROBORATED, UNILATERAL, UNRESOLVED = 'corroborated', 'unilateral', 'unresolved'
MINIMUM = 2
JOINT = 'Joint finding proposed:'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def fields(data, *keys):
    require(isinstance(data, dict), 'expected object')
    for key in keys:
        require(isinstance(data.get(key), str) and data[key].strip(), f'missing {key}')


def check_table(table, columns):
    require(len(table) >= 2, 'missing table')
    header = [s.strip().lower() for s in table[0].strip('|').split('|')]
    divider = [s.strip() for s in table[1].strip('|').split('|')]
    require(len(header) == len(divider) == 4 and
            all(title in cell for title, cell in zip(columns, header)) and
            all(re.fullmatch(r':?-{3,}:?', cell) for cell in divider), 'bad table header')


def check_people(people):
    require(isinstance(people, dict) and people, 'missing participants')
    for handle, person in people.items():
        require(re.fullmatch(r'[a-z0-9-]+', handle), 'invalid handle')
        fields(person, 'role', 'panel')
        require(person['role'] in ('lead', 'member', 'advisor'), 'invalid role')
        require(isinstance(person.get('out_of_scope', False), bool), 'invalid scope')
    return people


def check_reason(line):
    """An abstention names why the medium is outside the lens, on one line and nothing else."""
    require(line.startswith('Abstention: '), 'expected one abstention reason')
    reason = line[len('Abstention: '):].strip()
    require(not re.search(r'\b(?:verdict|joint finding proposed|abstention)\s*:', reason, re.I),
            'unexpected report field in abstention')
    require(any(c.isalpha() for c in reason) and '|' not in reason and not reason.startswith('<')
            and reason.casefold().strip(' .<>') not in {'none', 'n/a', 'reason', 'tbd'},
            'missing abstention reason')


def read_blind(text, handle, packet):
    """Return (outcome, rows) of a valid blind reply. A failed or malformed one raises ValueError."""
    require(isinstance(text, str), f'{handle}: no reply')
    lines = [s.strip() for s in text.splitlines() if s.strip()]
    require(len(lines) >= 4 and lines[0] == f"Critic: {handle} · Artifact: {packet['label']}"
            and re.fullmatch(r'(?:Verdict|Abstention): .+', lines[-1]), f'{handle}: wrong blind report')
    check_table(lines[1:-1], ('#', 'finding', 'evidence', 'severity'))
    excluded = packet['participants'][handle].get('out_of_scope', False)
    abstains = lines[-1].startswith('Abstention: ')
    require(not excluded or len(lines) == 4, f'{handle}: an excluded critic cannot report findings')
    if packet.get('focus'):
        require(len(lines) == 5 and not abstains, f'{handle}: a scoped vote requires exactly one row')
    if abstains:
        require(len(lines) == 4, f'{handle}: an abstaining critic cannot report findings')
        check_reason(lines[-1])
    rows = []
    for line in lines[3:-1]:
        parts = [s.strip() for s in re.split(r'(?<!\\)\|', line.strip('|'))]
        require(len(parts) == 4 and parts[0].isdigit() and all(parts) and
                parts[-1].strip('*') in TIERS, f'{handle}: invalid blind row')
        rows.append((handle, line.strip('|').split('|', 1)[1].strip()))
    # An in-scope critic may find nothing: an empty table and a verdict are a clean pass.
    return (ABSTAINED if excluded or abstains else FINDINGS if rows else CLEAN), rows


def blind_rows(text, handle, packet):
    return read_blind(text, handle, packet)[1]


def countable(person, advisory=False):
    """An explicit medium abstention stays visible but supplies no assessment."""
    roles = ('advisor',) if advisory else ('lead', 'member')
    return not person.get('out_of_scope', False) and person['role'] in roles


def tally(packet):
    """Classify every reply. `counted` holds the critics that count toward the minimum."""
    fields(packet, 'label')
    people = check_people(packet.get('participants'))
    outcomes, reasons = {}, {}
    for handle, person in people.items():
        try:
            outcomes[handle] = read_blind(person.get('report'), handle, packet)[0]
        except ValueError as error:
            outcomes[handle], reasons[handle] = FAILED, str(error)
    advisory = packet.get('scope') == 'advisory'
    counted = [h for h, p in people.items() if countable(p, advisory) and outcomes[h] in (FINDINGS, CLEAN)]
    return dict(outcomes=outcomes, reasons=reasons, retry=[h for h in people if outcomes[h] == FAILED],
                counted=counted, meets_minimum=len(counted) >= MINIMUM)


def third_voters(packet, contested):
    """Who may settle a contested severity: a counted critic of the sub-council both critics share."""
    people = check_people(packet.get('participants'))
    require(isinstance(contested, list) and len(contested) == 2 and len(set(contested)) == 2
            and set(contested) <= people.keys(), 'contested needs two different handles')
    require(packet.get('scope') != 'advisory', 'advisors do not vote')
    counted = tally(packet)['counted']
    panels = {h: set(re.findall(r'[\w-]+', p['panel'].lower())) for h, p in people.items()}
    shared = panels[contested[0]] & panels[contested[1]] - {'full', 'and'}
    if not set(contested) <= set(counted):
        return []
    return [h for h in counted if h not in contested and panels[h] & shared]


def critic_names(people):
    """Match handles, roster display names and short signatures, longest forms first."""
    aliases, signatures = [], []
    for handle, person in people.items():
        aliases.append(re.escape(handle))
        first, _, initial = handle.rpartition('-')
        if first and len(initial) == 1:
            aliases.append(re.escape(first) + r'\s+' + re.escape(initial) + r'\.?')
        # A project persona can have a display name unrelated to its handle.
        persona = person.get('persona', '')
        require(isinstance(persona, str), 'invalid persona')
        heading = re.match(r'# (.+?) — ', persona)
        if heading:
            display = heading[1].strip().rstrip('.')
            require(display, 'invalid persona heading')
            aliases.append(re.escape(display))
        elif first and len(initial) == 1:
            # A packet without the optional persona uses the roster's First I. convention.
            display = first.capitalize() + ' ' + initial.upper()
        else:
            continue
        short = re.fullmatch(r'(\S+)\s+([^\W\d_])', display)
        if short and short[1][0].isupper() and short[2].isupper():
            # Keep lowercase brand vocabulary such as "mark" and "art" intact.
            signatures.append('(?-i:' + re.escape(short[1]) + ')')
    forms = sorted(aliases, key=len, reverse=True) + signatures
    return re.compile(r'(?<![^\W_])(?:' + '|'.join(forms) + r')(?![^\W_])', re.I)


def checked_chair(text, people):
    """Check a finished round value, including any quoted or embedded fields."""
    require(not critic_names(people).search(text), 'cannot anonymize Chair input: critic name')
    # A slot may label a reply, but no slot may be assigned a claim in the supplied prose.
    require(not re.search(r'\b(?:s\d+\s+(?:owns?|wrote|reported|raised|authored|was assigned)\b|'
                          r'F\d+\s+(?:belongs to|(?:is |was )?(?:owned by|assigned to|from|by))\s+s\d+\b|'
                          r'assignments?\s*[:=])', text, re.I), 'cannot anonymize Chair input: private attribution')
    require(not re.search(r'\b(?:participants_by_handle|ownership|owners|owner_map|original_ratings|'
                          r'own_claims|own_findings|own_ids|F\d+["\'\s]*[:=→>\-]+["\'\s\[]*s\d+|'
                          r's\d+["\'\s]*[:=→>\-]+["\'\s\[]*F\d+)\b|\b(?:own|owner)["\'\\\s]*[:=]', text, re.I),
            'cannot anonymize Chair input: private attribution')
    return text


def chair_json(data, people, *, indent=None):
    """Check the delivered values, not fixed field labels or the static Chair instructions."""
    payload = json.dumps(data, ensure_ascii=False, indent=indent)
    pending = [json.loads(payload)]
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            for key, field in value.items():
                require(key in ('claims', 'slots', 'replies', 'status', 'text') or re.fullmatch(r's\d+', key),
                        'cannot anonymize Chair input: unexpected field')
                pending.append(field)
        elif isinstance(value, list):
            pending.extend(value)
        else:
            require(isinstance(value, str), 'invalid Chair input')
            checked_chair(value, people)
    return payload


def check_unrouted(text):
    # Critics never receive mailbox IDs. Refuse references even in an unfamiliar assignment format.
    require(not re.search(r'\bs\d+\b', text, re.I), 'cannot anonymize Chair input: private attribution')


def anonymous_reply(text, slot, people):
    """Keep the original for synthesis. The Chair sees a slot in place of the signed header."""
    check_unrouted(text)
    unsigned = re.sub(r'\A\s*Critic:[^\r\n]*', f'Critic: {slot} · Deliberation round', text)
    # JSON escaping turns a line break before a field into a literal n, hiding the word boundary.
    return checked_chair(critic_names(people).sub('[redacted]', unsigned), people)


def chair_input(data):
    """The convening procedure keeps the slot order, original replies and claim assignments."""
    people = check_people(data.get('participants'))
    claims, replies = data.get('claims'), data.get('replies')
    require(isinstance(claims, list) and claims and all(isinstance(c, str) and c.strip() for c in claims),
            'need anonymous claims')
    require(isinstance(replies, dict) and replies.keys() == people.keys(), 'need one reply per slot')
    slots = {}
    for n, handle in enumerate(people, 1):
        slot, text = f's{n:02}', replies[handle]
        require(text is None or isinstance(text, str) and text.strip(), 'invalid reply')
        slots[slot] = 'UNMEASURED' if text is None else anonymous_reply(text, slot, people)
    check_unrouted('\n'.join(claims))
    return chair_json(dict(claims=claims, replies=slots), people, indent=2)


def anonymize(packet):
    """Return (claims, ownership). Only the convening procedure keeps the map."""
    rows = [row for handle, person in packet['participants'].items()
            for row in blind_rows(person.get('report'), handle, packet)]
    require(rows, 'no findings for deliberation')
    people = packet['participants']
    names = critic_names(people)
    random.SystemRandom().shuffle(rows)
    claims, ownership = [], {handle: [] for handle in people}
    for n, (handle, row) in enumerate(rows, 1):
        content, tier = row.rsplit('|', 1)
        claim = f'F{n:03} | ' + names.sub('[redacted]', content) + '|' + tier
        check_unrouted(claim)
        claims.append(checked_chair(claim, people))
        ownership[handle].append(f'F{n:03}')
    return claims, ownership


def read_proposal(value):
    """Return (pair of claim ids, conclusion), or None for `none` with or without a reason."""
    value = value.strip()
    if re.fullmatch(r'''["'`*]*none["'`*]*(?:\s*[^\w\s].*|\s+because\s.*)?''', value, re.I):
        return None
    match = re.fullmatch(r'(F\d+)\s*\+\s*(F\d+)\s*:\s*([^<\s].*)', value)
    require(match and match[1] != match[2] and any(c.isalpha() for c in match[3]),
            'a joint proposal is "<own id> + <peer id>: <shared conclusion>" or "none"')
    return frozenset(match.groups()[:2]), match[3]


def match_joints(people, ownership, replies, advisory=False):
    """Give each joint proposal one state, by claim ids and owners only, never by wording.

    Corroborated is not approved: the moderator still reads both conclusions and decides whether
    they agree.
    """
    check_people(people)
    require(isinstance(ownership, dict) and isinstance(replies, dict)
            and ownership.keys() <= people.keys() and replies.keys() <= people.keys(),
            'ownership and replies need participant handles')
    owner = {}
    for handle, ids in ownership.items():
        for claim in ids:
            require(claim not in owner, f'{claim} has two owners')
            owner[claim] = handle
    found = []
    for handle, text in replies.items():
        require(isinstance(text, str), f'{handle}: no reply')
        values = [line.strip()[len(JOINT):].strip() for line in text.splitlines()
                  if line.strip().startswith(JOINT)]
        for value in values or ['']:
            entry = dict(by=handle, proposal=value, claims=[], state=UNRESOLVED, usable=False)
            try:
                proposal = read_proposal(value)
                if proposal is None and len(values) == 1:
                    continue
                if proposal:
                    entry['claims'] = sorted(proposal[0], key=lambda claim: (int(claim[1:]), claim))
                    entry['conclusion'] = proposal[1]
                require(len(values) == 1, 'expected exactly one joint line in the reply')
                require(owner.keys() >= set(entry['claims']), 'unknown claim id')
                require(sum(owner[claim] == handle for claim in entry['claims']) == 1,
                        'needs one own and one peer claim')
                entry['usable'] = True
            except ValueError as error:
                entry['why'] = str(error)
            found.append(entry)
    pairs = []
    for entry in found:
        if not entry['usable']:
            continue
        peer = next(owner[claim] for claim in entry['claims'] if owner[claim] != entry['by'])
        twins = [e for e in found if e['by'] == peer and e['claims'] == entry['claims']]
        if not countable(people[entry['by']], advisory):
            entry.update(state=UNILATERAL, why='this seat does not count')
        elif not countable(people[peer], advisory):
            entry.update(state=UNILATERAL, why='the peer seat does not count')
        elif not twins:
            entry.update(state=UNILATERAL, why='the owner of the peer claim did not name this pair')
        elif not twins[0]['usable']:
            entry.update(why='the matching proposal is itself unresolved')
        else:
            entry.update(state=CORROBORATED, why='both owners named this pair')
            if entry['by'] < peer:
                pairs.append(dict(claims=entry['claims'], conclusions={
                    e['by']: e['conclusion'] for e in (entry, twins[0])}, moderator_must_confirm_agreement=True))
    for entry in found:
        del entry['usable']
    return dict(proposals=found, corroborated=pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('outcomes', 'claims', 'chair', 'joints', 'collector', 'selftest'))
    parser.add_argument('project_command', nargs=argparse.REMAINDER, help='only for collector, after --')
    args = parser.parse_args()
    command = args.command
    project = args.project_command[args.project_command[:1] == ['--']:]
    if bool(project) != (command == 'collector'):
        parser.error('collector needs a command after --, and nothing else takes one')
    if command == 'collector':
        sys.path.insert(0, str(Path(__file__).resolve().parent))  # python3 -I leaves it out.
        from _council import collector
        return collector.main(project)
    if command == 'selftest':
        tests = Path(__file__).resolve().parent / '_council' / 'test_check.py'
        return subprocess.call([sys.executable, '-I', str(tests)])
    data = json.load(sys.stdin)
    require(isinstance(data, dict), 'expected object')
    if command == 'chair':
        print(chair_input(data))
        return 0
    if command == 'outcomes':
        result = tally(data)
        if 'contested' in data:
            result['third_voters'] = third_voters(data, data['contested'])
    elif command == 'claims':
        require(tally(data)['meets_minimum'], 'need at least two countable critics')
        claims, ownership = anonymize(data)
        result = dict(claims=claims, ownership=ownership)
    else:
        result = match_joints(data.get('participants'), data.get('ownership'), data.get('replies'),
                              data.get('scope') == 'advisory')
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except ValueError as error:
        print(f'council: {error}', file=sys.stderr)
        sys.exit(1)

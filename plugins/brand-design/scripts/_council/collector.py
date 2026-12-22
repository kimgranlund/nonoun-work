"""Feed synthetic blind replies to a project's own collector and compare it with council_check.py."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from council_check import ABSTAINED, require, tally
from council_codex import blind_messages

SEAT, LABEL, SECONDS = 'ear', 'Synthetic page', 30
VERDICT, ABSTENTION = 'Verdict: ', 'Abstention: '
TABLE = '| # | Finding | Evidence | Severity |\n|---|---|---|---|\n'
ROW = '| 1 | The line needs two breaths | line 3 | Major |\n'
STANDARD = VERDICT + 'Every line reads aloud in one breath.'
WORK = VERDICT + 'It needs work.'
EXCLUDED = ABSTENTION + 'This is a written page and my lens is spoken copy.'

# The words the replies above follow. When one changes in a judge text, update the replies, the
# parser in council_check.py and these lines together. White space is ignored.
JUDGE_SECTION = '## Output contract (blind phase)'
JUDGE_WORDS = (
    # The whole block, so an added, dropped or reordered line shows too.
    '``` Critic: <persona name> · Artifact: <path/label> '
    '| # | Finding | Evidence (quote/file:line) | Severity | '
    'Verdict: <1–2 sentences, this persona\'s own voice> ```',
    'With no defect, keep the table header and separator with zero rows and state the standard met in '
    'the verdict.',
    'When your persona explicitly excludes this medium, keep the empty table and end with one line '
    '`Abstention: <why this medium is outside your lens>` in place of the verdict.',
)
CODEX_WORDS = (
    'Only if your persona explicitly excludes this medium, give an empty table and end with one line '
    '"Abstention: " and the reason, in place of the verdict.',
    f'Begin with Critic: {SEAT} · Artifact: {LABEL}',
    'End with Verdict: and your verdict on one line, unless you abstain.',
)
CODEX_EXCLUDED_WORDS = (
    'This medium is outside your lens. Give an empty table and end with one line "Abstention: " and the '
    'reason, in place of the verdict.',
)


def reply(footer, rows=''):
    return f'Critic: {SEAT} · Artifact: {LABEL}\n{TABLE}{rows}{footer}'


# name, reply, declared out of scope before dispatch
CASES = (
    ('spoken-only abstention', reply(EXCLUDED), False),
    ('clean in-scope verdict', reply(STANDARD), False),
    ('verdict with one finding', reply(WORK, ROW), False),
    ('malformed: no footer', reply('', ROW), False),
    ('malformed: empty verdict', reply(VERDICT, ROW), False),
    ('malformed: abstention without a reason', reply(ABSTENTION + 'none'), False),
    ('malformed: abstention and verdict', reply(EXCLUDED + '\n' + WORK), False),
    ('no reply', '', False),
    ('abstention that carries a finding', reply(EXCLUDED, ROW), False),
    ('declared exclusion that carries a finding', reply(WORK, ROW), True),
)


def packet(text='', excluded=False):
    seat = dict(role='member', panel='voice', persona='Judge spoken copy only.', report=text)
    if excluded:
        seat['out_of_scope'] = True
    return dict(label=LABEL, artifact='A synthetic page.', context='None.', participants={SEAT: seat})


def codex_prompt(excluded=False):
    """The Codex runner's own instructions to an in-scope or a declared out-of-scope critic, without
    the judge text it inlines."""
    blank = packet(excluded=excluded)
    del blank['participants'][SEAT]['report']
    return blind_messages(blank, '')['s01']


def drift(judge, codex, codex_excluded):
    """List each instruction the replies rely on that a judge text no longer gives."""
    section = judge.partition('\n' + JUDGE_SECTION + '\n')[2].partition('\n## ')[0]
    return [f'{source}: {words}'
            for source, text, wanted in (('agents/brand-judge.md', section, JUDGE_WORDS),
                                         ('scripts/council_codex.py', codex, CODEX_WORDS),
                                         ('scripts/council_codex.py, out of scope', codex_excluded,
                                          CODEX_EXCLUDED_WORDS))
            for words in wanted if words not in ' '.join(text.split())]


def ask(command, data):
    """Return the collector's answer. Anything but a complete answer raises ValueError."""
    try:
        run = subprocess.run(command, input=json.dumps(data).encode(), capture_output=True, timeout=SECONDS)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ValueError(f'no answer ({error})')
    if run.returncode:
        last = run.stderr.decode('utf-8', 'replace').strip().splitlines()[-1:]
        raise ValueError(f'no answer (exit {run.returncode}{": " + last[0] if last else ""})')
    try:
        answer = json.loads(run.stdout.decode('utf-8'))
    except ValueError:
        raise ValueError('no answer (its output is not one JSON object)')
    require(isinstance(answer, dict) and isinstance(answer.get('outcomes'), dict)
            and SEAT in answer['outcomes'], f'no answer (no `outcomes` entry for seat {SEAT})')
    return answer


def compare(command):
    """Return (differences as (case, what differs), fields the collector never answered)."""
    differences, silent = [], set()
    for name, text, excluded in CASES:
        data = packet(text, excluded)
        want = tally(data)
        try:
            got = ask(command, data)
        except ValueError as error:
            differences.append((name, f'{error}, council_check.py says {want["outcomes"][SEAT]}'))
            continue
        said, expected = got['outcomes'][SEAT], want['outcomes'][SEAT]
        if said != expected:
            note = ' (an exclusion by medium, not missing evidence)' if expected == ABSTAINED else ''
            differences.append((name, f'the collector says {said}, council_check.py says {expected}{note}'))
        for key in ('retry', 'counted'):
            if key not in got:
                silent.add(key)
            elif got[key] != want[key]:
                differences.append((name, f'the collector gives {key} {json.dumps(got[key])}, '
                                          f'council_check.py gives {json.dumps(want[key])}'))
    return differences, sorted(silent)


def main(command):
    judge = (HERE.parent / 'agents' / 'brand-judge.md').read_text(encoding='utf-8')
    stale = drift(judge, codex_prompt(), codex_prompt(excluded=True))
    require(not stale, 'the synthetic replies no longer match the judge instructions. Missing from '
            + '; '.join(stale))
    differences, silent = compare(command)
    for name, what in differences:
        print(f'DIFFERENT {name}: {what}')
    if silent:
        print('NOT COMPARED', ', '.join(silent) + ': the collector does not report it')
    print(f'{len(CASES) - len({name for name, _ in differences})} of {len(CASES)} synthetic replies agree. No model was called.')
    return 1 if differences else 0

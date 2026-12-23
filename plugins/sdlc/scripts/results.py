#!/usr/bin/env python3
"""One declared result schema per role, and the validator every role result passes before the pipeline reads it.

Usage: results.py validate <result.md> [--role R] [--headerless]
                                                    exit 0, or print one "results.py: <file>: <reason>" line and exit 1;
                                                    --headerless (needs --role): the file has no header yet, dispatch.py record adds it
       results.py schema [--role R]                 print <role> TAB <key> TAB <allowed|-> TAB <sections>, one line per role
       results.py key <role>                        print the key section name of the role
       results.py solo-report <report.md> --handoff <handoff.md> [--base SHA] [--root DIR]
                                                    exit 0, or print the spans a `verify: needed` solo report left without an exit-code line and
                                                    what its `## Rule proofs` section lacks (rule_proofs_error), and exit 1; --base is the commit the
                                                    build started from, --root its tree (default: the current directory)
       results.py selftest                          prove the rules on temp fixtures

SCHEMA below is the only copy of the table. Each role has a key section (required), an allowed set for the
key section's first non-blank line (empty when the role has none), and the declared section order taken from
the "## " lines of the output template in agents/<role>.md. Only the key section is required; any other
declared section is optional, but the declared sections that are present must appear in the declared order
(first occurrences). Undeclared "## " headings (a planner's "## Step <n>: ...") are ignored.

Parsing matches run.sh and steps.section(): a heading matches when line.rstrip() == "## <Name>"; a section's
body runs to the next line starting with "## "; the key value is the first non-blank body line, stripped and
lowercased, and must re.fullmatch one allowed regex. The first line must be the header run.sh writes:
<!-- role=<r> level=<L> model=<m> effort=<e>[ key=value ...] -->.

A Codex report keeps its host envelope (T-0506): run.sh stores the report as received under that header, so a
stored Codex result may carry one `profile: <fingerprint>` line directly after the header (blank lines allowed).
It is not a section and is skipped; any other first line that starts `profile:` is a malformed envelope. The role
body that follows is validated by the same rules, so a valid envelope never excuses a missing or misordered section.

A verifier criterion has four states (T-0408, docs/specs/sdlc/verifier-held-criteria.md): pass, fail,
`unmet-dependency <subject>` and `deferred <owner>`. The Verdict keeps its three values; validate (not
structure_error) refuses Verdict pass beside any criterion line that is not pass or beside a ## Criteria bullet
CRITERION_RE cannot parse (T-1187; a bullet indented under a parsed criterion is its evidence, T-1229), and a held line with no #ref or no Evidence text. criteria_states and settled_refs read those
lines for steps.py. checked_verdict is the verdict a decision acts on: a pass that validate's criteria rules refuse
reads `invalid`, never absent, so no reader falls back to an older pass. recorded_verdict is the verdict a report over
past records counts: the same, except that a result with no role header keeps its headline.

The ui-designer key section `Mode` names the mode the run took (T-0520): plan, review, or generate, or
`blocked: <question>` when the handoff's `mode:` line is missing or unknown (the same shape as `inherited red: <tests>`).
A review-mode result also needs `## Verdict` pass, pass-with-notes or changes-required (T-0649); validate refuses pass or
pass-with-notes beside a `## Findings` line marked `blocking`. Plan and generate results need no Verdict.

Importable from the same scripts/ dir: SCHEMA, ROLES, validate, structure_error, key_value, checked_verdict,
recorded_verdict, attempt_reported, criteria_states, settled_refs, unparsed_criteria, VERIFIER_REQUEST_NOTE,
loosened_checks, LOOSENED_NOTE.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile

_INHERITED = ('inherited', r'inherited red: .+', 'inherited red: <tests>')
_BLOCKED_Q = ('blocked', r'blocked: .+', 'blocked: <question>')

SCHEMA = {
    'builder': {
        'key': 'Status',
        'allowed': (('done', r'done', 'done'), ('blocked', r'blocked', 'blocked'), _INHERITED),
        'sections': ('Status', 'Changes', 'Checks', 'Notes'),
    },
    'verifier': {
        'key': 'Verdict',
        'allowed': (('pass', r'pass', 'pass'), ('fail', r'fail', 'fail'), _INHERITED),
        'sections': ('Verdict', 'Criteria', 'Out of scope changes', 'For the next attempt', 'Notes'),
    },
    'plan-reviewer': {
        'key': 'Verdict',
        'allowed': (('pass', r'pass', 'pass'), ('replan', r'replan', 'replan'), ('blocked', r'blocked', 'blocked')),
        'sections': ('Verdict', 'Findings', 'Missing decisions'),
    },
    'planner': {'key': 'Goal', 'allowed': (), 'sections': ('Goal', 'Assumptions', 'Risks')},
    'researcher': {'key': 'Answer', 'allowed': (), 'sections': ('Answer', 'Findings', 'Conflicts and gaps', 'Carry forward')},
    'scout': {'key': 'Map', 'allowed': (), 'sections': ('Map', 'Entry points', 'Not found', 'Carry forward')},
    'archaeologist': {
        'key': 'Summary', 'allowed': (),
        'sections': ('Summary', 'Decisions', 'Landmines', 'Inferred', 'Carry forward'),
    },
    'architect': {
        'key': 'Approach', 'allowed': (),
        'sections': (
            'Approach', 'Interfaces', 'Constraints and assumptions', 'Rejected alternatives', 'Risks', 'Carry forward',
        ),
    },
    'filer': {
        'key': 'Warnings', 'allowed': (),
        'sections': ('Warnings', 'PR title', 'PR body', 'Changelog entry', 'Follow-ups'),
    },
    'solo': {'key': 'Output', 'allowed': (), 'sections': ('Output',)},
    'ui-designer': {
        'key': 'Mode',
        'allowed': (('plan', r'plan', 'plan'), ('review', r'review', 'review'), ('generate', r'generate', 'generate'), _BLOCKED_Q),
        'sections': ('Mode', 'Verdict', 'Decisions', 'Findings', 'Guidance gaps', 'Changes', 'Context used', 'Carry forward'),
    },
}
UI_VERDICTS = ('pass', 'pass-with-notes', 'changes-required')
BLOCKING_RE = re.compile(r'^\s*[-*]\s*.+?:\s*blocking:', re.I)
ROLES = tuple(SCHEMA)

HEADER = re.compile(r'^<!-- role=([a-z-]+) level=(L[1-5]) model=(\S+) effort=(\S+)((?: [a-z_]+=\S+)*) -->$')
ENVELOPE = re.compile(r'profile:\s*\S+')
ENVELOPE_REASON = 'malformed profile envelope (want one `profile: <fingerprint>` line directly after the header)'
HEADER_REASON = 'first line is not a <!-- role=<r> level=<L> model=<m> effort=<e> --> header'


def displays(role):
    return '|'.join(a[2] for a in SCHEMA[role]['allowed'])


def _lines(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read().splitlines()


def _first_heading(lines, name):
    """Index of the first line that is the heading '## <name>', or None."""
    want = f'## {name}'
    return next((i for i, line in enumerate(lines) if line.rstrip() == want), None)


def _key_body_value(lines, name):
    """(present, value): value is the first non-blank line under the heading, stripped ('' when none)."""
    i = _first_heading(lines, name)
    if i is None:
        return False, ''
    for rest in lines[i + 1:]:
        if rest.startswith('## '):
            break
        if rest.strip():
            return True, rest.strip()
    return True, ''


def _token(role, value):
    """The allowed token the value matches (case-insensitive), or None."""
    low = value.lower()
    return next((tok for tok, rx, _ in SCHEMA[role]['allowed'] if re.fullmatch(rx, low)), None)


def _check(path, role, value_checks, headerless=False):
    if role is not None and role not in SCHEMA:
        raise ValueError(f'unknown role {role}')
    if not os.path.isfile(path):
        return 'no such file'
    try:
        lines = _lines(path)
    except OSError as e:
        return f'cannot read: {e.strerror}'
    if not any(line.strip() for line in lines):
        return 'empty result'
    if headerless and not HEADER.match(lines[0].rstrip()):
        # T-0538: a role validating its own result file before dispatch.py record adds the header.
        if role is None:
            return '--headerless needs --role'
        lines = [f'<!-- role={role} level=L1 model=x effort=x -->'] + lines
    m = HEADER.match(lines[0].rstrip())
    if not m:
        return HEADER_REASON
    head_role = m.group(1)
    if head_role not in SCHEMA:
        return f'unknown role {head_role} in header'
    if role is not None and head_role != role:
        return f'header role={head_role} does not match --role {role}'
    role = head_role
    first = next((line.strip() for line in lines[1:] if line.strip()), '')
    if first.startswith('profile:') and not ENVELOPE.fullmatch(first):
        return ENVELOPE_REASON
    spec = SCHEMA[role]
    key = spec['key']
    if value_checks or not spec['allowed']:
        present, value = _key_body_value(lines, key)
        if not present:
            return f'lacks ## {key}' + (f' ({displays(role)})' if spec['allowed'] else '')
        if spec['allowed'] and _token(role, value) is None:
            return f'## {key} first line "{value}" is not one of {displays(role)}'
    # Declared sections present, in file order of their first occurrence.
    found = []
    for name in spec['sections']:
        i = _first_heading(lines, name)
        if i is not None:
            found.append((i, name))
    found.sort()
    pos = {name: n for n, name in enumerate(spec['sections'])}
    for (_, above), (_, cur) in zip(found, found[1:]):
        if pos[cur] < pos[above]:
            return f'## {above} comes before ## {cur}'
    if value_checks and role == 'verifier':
        return _criteria_error(lines)
    if value_checks and role == 'ui-designer':
        return _ui_review_error(lines)
    return None


def validate(path, role=None, headerless=False):
    """None when the result at path is valid, else one reason string. headerless (T-0538): a first line that is
    not a header is read as the body of a result whose header dispatch.py record adds later; needs a role."""
    return _check(path, role, True, headerless)


def structure_error(path, role=None):
    """validate() without the key presence and value checks for roles with an allowed set."""
    return _check(path, role, False)


def key_value(path, role):
    """The allowed token for the key section's value, or None. Ignores the header; never raises."""
    try:
        spec = SCHEMA.get(role)
        if not spec or not spec['allowed']:
            return None
        present, value = _key_body_value(_lines(path), spec['key'])
        return _token(role, value) if present else None
    except Exception:
        return None


def attempt_reported(attempt_path, role):
    """True when the result file beside an attempt record (<stem>.md for <stem>.attempt.json) holds a key-section
    value from SCHEMA (a verdict): the role finished and reported, whatever the record's status says (T-0445)."""
    name = os.path.basename(attempt_path)
    if not name.endswith('.attempt.json'):
        return False
    return key_value(os.path.join(os.path.dirname(attempt_path), name[:-len('.attempt.json')] + '.md'), role) is not None


CRITERION_RE = re.compile(
    r'^\s*(?:[-*]\s*)?(?:\d+\.\s*)?(?:#(?:(step-\d+|ticket)#)?(\d+)\s+)?(.+?):\s+'
    r'(pass|fail|unmet-dependency\s+\S+|deferred\s+\S+)\.\s*Evidence:(.*)$', re.I)
# The criterion line form a native verifier request states (T-1258): the role profile alone was not enough, a Codex verifier
# twice dropped `Evidence:`. It lives beside CRITERION_RE, and codex-selftest.py feeds the example to validate().
CRITERION_EXAMPLE = '- #1 packaging: pass. Evidence: check-packaging.py exit 0'
VERIFIER_REQUEST_NOTE = (
    'Criterion line format: under ## Criteria, write one line per criterion as\n'
    '- #<k> <criterion>: <state>. Evidence: <command and output, or file:line>\n'
    'where <state> is pass, fail, unmet-dependency <subject> or deferred <owner>. The word Evidence: is required. '
    'A line the parser accepts:\n' + CRITERION_EXAMPLE + '\n'
    'Before you return, check every line under ## Criteria against this format and fix each line that does not match.')
# T-1297: what dispatch.py prepare adds to a verifier's prompt with write_areas: on, and lanes.py finish then reads (loosened_checks).
# It is no SCHEMA section: agents/verifier.md does not declare it, and a result without it stays valid.
LOOSENED = 'Loosened checks'
LOOSENED_NOTE = (
    'One required section more than your instructions define: directly after ## Out of scope changes write\n## ' + LOOSENED + '\n'
    'with the one word None, or one line per check this change loosens: `- <file>: <what no longer stops>`. A change loosens a check when it '
    'removes or skips a test or a guard, raises a limit or a time budget, widens an allowed list, or makes a refusal a warning. Adding or '
    'tightening one is not listed. Read the diff for it, also for a test replaced by a narrower one. A line here asks a person to approve the '
    'landing; it does not by itself make the Verdict fail.')
SETTLE_RE = re.compile(r'^\s*[-*]\s*`?#?(step-\d+|ticket)#(\d+)`?\s*$')
OWNER_SETTLE_RE = re.compile(r'^\s*[-*]\s*(step-\d+|ticket)#(\d+)\s+(\S+):\s+(.+?)\s+at\s+([0-9a-f]{7,40})\s*$')


def notes_lines(path):
    """The non-blank lines of a verifier result's ## Notes section (nits no criterion names), else []."""
    try:
        lines = open(path).read().splitlines()
    except OSError:
        return []
    return [l.strip() for l in _section_lines(lines, 'Notes') if l.strip() and l.strip().lower() != 'none']


def _section_lines(lines, name):
    i = _first_heading(lines, name)
    if i is None:
        return []
    out = []
    for rest in lines[i + 1:]:
        if rest.startswith('## '):
            break
        out.append(rest)
    return out


def loosened_checks(path):
    """The lines under ## Loosened checks of a verifier result (T-1297): [] when it says None, None when the section is missing or empty."""
    try:
        lines = [l.strip() for l in _section_lines(_lines(path), LOOSENED) if l.strip()]
    except OSError:
        return None
    return [l for l in lines if not re.fullmatch(r'(?:[-*]\s+)?`?none`?\.?', l, re.I)] if lines else None


def criteria_states(path):
    """[{scope, k, state, who, evidence}] for each line under ## Criteria that ends `: <state>. Evidence: ...`;
    state is pass, fail, unmet-dependency or deferred, who the subject or owner token ('' for pass and fail),
    scope the `step-<n>` or `ticket` of a qualified `#step-1#4` ref (None when the line has `#<k>` or no ref),
    k its ordinal (None when the line has no ref). A line that does not match is ignored here; validate and
    checked_verdict refuse a pass beside one (unparsed_criteria). Never raises."""
    try:
        lines = _lines(path)
    except OSError:
        return []
    out = []
    for line in _section_lines(lines, 'Criteria'):
        m = CRITERION_RE.match(line)
        if not m:
            continue
        word = m.group(4).split()
        out.append({'scope': m.group(1), 'k': int(m.group(2)) if m.group(2) else None, 'state': word[0].lower(),
                    'who': word[1] if len(word) > 1 else '', 'evidence': m.group(5).strip()})
    return out


def settled_refs(path):
    """[(scope, k)] for each `- step-<n>#<k>` or `- ticket#<k>` item under ## Settles. Never raises."""
    try:
        lines = _lines(path)
    except OSError:
        return []
    return [(m.group(1), int(m.group(2))) for m in map(SETTLE_RE.match, _section_lines(lines, 'Settles')) if m]


def owner_settled(path):
    """[(scope, k, owner)] for each `- <ref> <owner>: <evidence> at <sha7>` line under ## Settled by owner, the lines
    `dispatch.py settle-held` appends when the owner of a deferred criterion settled it with evidence (T-0684). Never raises."""
    try:
        lines = _lines(path)
    except OSError:
        return []
    return [(m.group(1), int(m.group(2)), m.group(3))
            for m in map(OWNER_SETTLE_RE.match, _section_lines(lines, 'Settled by owner')) if m]


def _ref_text(c):
    if c['k'] is None:
        return '#<ref>'
    return '#' + (f"{c['scope']}#" if c['scope'] else '') + str(c['k'])


CRITERION_BULLET_RE = re.compile(r'\s*(?:[-*]|\d+\.)\s+\S')


FAIL_WORD_RE = re.compile(r'(?i)(?:^|[:,]\s*|\s[-\u2013\u2014]\s+)fail(?![\w-])')


def states_fail(line):
    """True when the line states a fail (T-1229): the standalone word `fail`, any case, at the start of the bullet text
    or right after a colon, a comma or a spaced dash, once `*`, `_` and backticks and the bullet marker are removed.
    `failed`, `fail-closed`, `fail_x` and prose that only mentions a fail mid-sentence are evidence."""
    text = re.sub(r'[*_`]', '', line)
    return bool(FAIL_WORD_RE.search(re.sub(r'^\s*(?:[-*]|\d+\.)\s+', '', text)))


def unparsed_criteria(lines):
    """The ## Criteria bullet lines (`- `, `* ` or `1. `) of a result's lines that CRITERION_RE cannot parse (T-0696,
    T-1187): such a line hides a criterion's state, so no pass or settled hold may stand beside it. A bullet indented
    deeper than the parsed criterion above it is that criterion's evidence (T-1229) and is skipped, unless it states
    a fail (states_fail); a column-0 bullet, or an indented one with no parsed criterion above, is not."""
    out, parent = [], None
    for l in _section_lines(lines, 'Criteria'):
        indent = len(l.expandtabs(4)) - len(l.expandtabs(4).lstrip())
        if CRITERION_RE.match(l):
            parent = indent
        elif CRITERION_BULLET_RE.match(l):
            if parent is not None and indent > parent and not states_fail(l):
                continue
            out.append(l.strip())
            parent = None
    return out


def _criteria_error(lines):
    """The reason a verifier result breaks the held-criteria rules, else None: a held line needs its #<ref> and
    Evidence text, and Verdict pass cannot sit beside a criterion line that is not pass, nor beside a ## Criteria
    bullet CRITERION_RE cannot parse (T-1187: it hides that criterion's state). A fail may keep such a line."""
    states = []
    for line in _section_lines(lines, 'Criteria'):
        m = CRITERION_RE.match(line)
        if m:
            word = m.group(4).split()
            states.append({'scope': m.group(1), 'k': int(m.group(2)) if m.group(2) else None,
                           'state': word[0].lower(), 'who': word[1] if len(word) > 1 else '',
                           'evidence': m.group(5).strip()})
    for c in states:
        if c['state'] in ('unmet-dependency', 'deferred'):
            if c['k'] is None:
                return 'held criterion needs its #<ref>'
            if not c['evidence']:
                return f'held criterion {_ref_text(c)} needs Evidence text'
    present, value = _key_body_value(lines, SCHEMA['verifier']['key'])
    if present and value.lower() == 'pass':
        bad = unparsed_criteria(lines)
        if bad:
            return f'## Verdict pass beside the unparsed ## Criteria line "{bad[0][:80]}" (want `<criterion>: <state>. Evidence: <text>`)'
        for c in states:
            if c['state'] != 'pass':
                return f"## Verdict pass but {_ref_text(c)} is {c['state']}" + (f" {c['who']}" if c['who'] else '')
    return None


def _ui_review_error(lines):
    """The reason a ui-designer review result breaks the verdict rules, else None: review mode needs a ## Verdict
    from UI_VERDICTS, and pass or pass-with-notes cannot sit beside a finding marked blocking."""
    if _token('ui-designer', _key_body_value(lines, 'Mode')[1]) != 'review':
        return None
    present, value = _key_body_value(lines, 'Verdict')
    if not present:
        return f'review mode lacks ## Verdict ({"|".join(UI_VERDICTS)})'
    if value.lower() not in UI_VERDICTS:
        return f'## Verdict first line "{value}" is not one of {"|".join(UI_VERDICTS)}'
    if value.lower() != 'changes-required' and any(BLOCKING_RE.match(l) for l in _section_lines(lines, 'Findings')):
        return f'## Verdict {value} beside a blocking finding (want changes-required)'
    return None


INVALID = 'invalid'


def checked_verdict(path):
    """The verifier verdict a pipeline decision may act on (T-1187): key_value's token ('pass', 'fail', 'inherited',
    or None when ## Verdict is absent or unknown), except INVALID for a pass the result's own ## Criteria contradict or
    leave unparsed (_criteria_error). INVALID is not None on purpose: an invalid current report is present evidence that
    fails, so a reader never falls back to an older pass. Needs no header (board.py reads headerless results); never raises."""
    tok = key_value(path, 'verifier')
    if tok != 'pass':
        return tok
    try:
        return INVALID if _criteria_error(_lines(path)) else tok
    except Exception:
        return INVALID


def recorded_verdict(path):
    """The verdict a report over past records counts (T-1252: solo_stats.py, digest.py, the traces readers):
    checked_verdict when line 1 is the role header dispatch.py record writes, else the headline token (key_value),
    because a result without that header predates the criteria rules. Never for a pipeline decision; never raises."""
    try:
        headed = HEADER.match((_lines(path) or [''])[0].rstrip())
    except OSError:
        return None
    return checked_verdict(path) if headed else key_value(path, 'verifier')


def criterion_spans(handoff_text):
    """The command-like code spans of a ticket handoff's acceptance criteria: the bullets under `## Acceptance
    criteria` and the `Done when:` lines, outside ``` fences, a repeat once (steps.line_spans picks the spans)."""
    import steps
    out, inside, fenced = [], False, False
    for line in handoff_text.splitlines():
        if line.startswith('## '):
            inside, fenced = line.rstrip() == '## Acceptance criteria', False
        elif line.lstrip().startswith('```'):
            fenced = not fenced
        elif not fenced and ((inside and re.match(r'\s*[-*] ', line)) or re.match(r'\s*[-*] Done when:', line)):
            out += [t for t in steps.line_spans(line) if t not in out]
    return out


HOST_UNRUN = 'not run (host sandbox)'


def host_unrun(path):
    """T-0779: True when the solo report at path holds a `not run (host sandbox)` line, a criterion the host sandbox kept the
    solo from running; such a report needs a verifier at any level, since no one else runs that criterion before close."""
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return HOST_UNRUN in f.read()
    except (OSError, TypeError, ValueError):
        return False


def solo_report_error(report_text, spans):
    """None, or the spans a solo report that says `verify: needed` lists without an exit-code line (T-0471, the
    Run-verbatim rule in agents/solo.md): a report line holds the span exactly as written in backticks and `exit <n>`,
    or `not run (host sandbox)` (T-0779): the host worktree sandbox refuses git and a quoted argument, the verifier runs it."""
    if not re.search(r'(?m)^\s*(?:[-*] )?verify: needed\b', report_text):
        return None
    lines = report_text.splitlines()
    missing = [s for s in spans if not any(f'`{s}`' in ln and re.search(r'\bexit \d+\b|\bnot run \(host sandbox\)', ln) for ln in lines)]
    if not missing:
        return None
    return 'verify: needed without an exit-code line for: ' + '; '.join(f'`{s}`' for s in missing)


RULE_PROOFS = '## Rule proofs'
RULE_LINE = re.compile(r'[-*] (.*?) \| (.*) \| red: (.*)')
RULE_FIX = (f'under `{RULE_PROOFS}` write one line per rule the change adds to code, `- <rule> | <case> | red: <what the case '
            'printed with the rule removed>`, or `none: <reason>` when it adds none')


def rule_proofs_error(report_text, base=None, root='.'):
    """None, or why a solo report does not show each rule its change adds failing without it (T-1271). A `## Rule proofs`
    section is judged by its bullets and its `none:` line, whatever the diff; without one, the diff of root against base
    decides: a changed path that is not docs, a record or a .md file needs the section. A report whose first line is
    `blocked:` or `already fixed:` has nothing to prove, and with no base a report without the section passes (an older one)."""
    def says(text):
        return re.search(r'\w', text)
    lines = [ln.strip() for ln in report_text.splitlines()]
    if next(filter(None, lines), '').startswith(('blocked:', 'already fixed:')):
        return None
    if RULE_PROOFS in lines:
        body = lines[lines.index(RULE_PROOFS) + 1:]
        body = body[:next((i for i, ln in enumerate(body) if ln.startswith(('# ', '## '))), len(body))]
        none = [ln for ln in body if re.match(r'(?:[-*] )?none:', ln)]
        rules = [ln for ln in body if ln.startswith(('- ', '* ')) and ln not in none]
        bad = [ln for ln in rules if not (m := RULE_LINE.fullmatch(ln)) or not all(says(g) for g in m.groups())]
        if bad:
            return f'rule proof without a rule, a case and a red run: {bad[0]}; {RULE_FIX}'
        if any(not says(ln.split('none:', 1)[1]) for ln in none):
            return f'`none:` without a reason; {RULE_FIX}'
        if bool(rules) == bool(none):
            return f'`{RULE_PROOFS}` holds {"both rules and `none:`" if rules else "no rule and no `none:`"}; {RULE_FIX}'
        return None
    if not base:
        return None
    import verify_scope  # local: it imports this module
    top = verify_scope.toplevel(root)
    if not top:
        return f'{root} is not in a git repository; pass --root <the tree the change is in>'
    try:
        paths = verify_scope.changed_paths(top, base)
    except ValueError as e:
        return f'cannot read the diff ({e}); pass --base <the commit the build started from> and --root <its tree>'
    if not paths:
        return f'no changes against {base} in {top}; pass --root <the tree the change is in>'
    code = next((p for p in paths if not verify_scope.docs_path(p) and not p.endswith('.md')), None)
    return code and f'the diff touches code ({code}) and the report has no `{RULE_PROOFS}` section; {RULE_FIX}'


def schema_lines(role=None):
    out = []
    for r in ROLES:
        if role is None or r == role:
            s = SCHEMA[r]
            out.append('\t'.join((r, s['key'], displays(r) or '-', '|'.join(s['sections']))))
    return out


def _steps_cases(case):
    """steps.py next, run as a subprocess from this scripts/ dir, refuses a headerless builder result;
    a copy beside an accept-all results.py does not (the negative control)."""
    here = os.path.dirname(os.path.abspath(__file__))
    with tempfile.TemporaryDirectory(prefix='results-steps-') as tmp:
        d = os.path.join(tmp, 'step-1')
        os.mkdir(d)
        with open(os.path.join(d, 'handoff.md'), 'w', encoding='utf-8') as f:
            f.write('## Task goal\ng\n\n## Step 1: x\nlevel: L2\n')
        with open(os.path.join(d, 'runs.jsonl'), 'w', encoding='utf-8') as f:
            f.write('{"file": "builder-L2.md"}\n')
        builder = os.path.join(d, 'builder-L2.md')

        def first_line(steps_py):
            p = subprocess.run([sys.executable, steps_py, 'next', d], capture_output=True, text=True)
            return (p.stdout.splitlines() or [f'(rc={p.returncode}, no stdout: {p.stderr.strip()})'])[0]

        with open(builder, 'w', encoding='utf-8') as f:
            f.write('## Status\ndone\n')
        got = first_line(os.path.join(here, 'steps.py'))
        ok = got.startswith('invalid result:') and 'builder-L2.md: ' in got
        case('steps.py next on a headerless builder result prints invalid result, not verify',
             True if ok else got, True)
        accept = os.path.join(tmp, 'accept-all')
        os.mkdir(accept)
        for name in sorted(n for n in os.listdir(here) if n.endswith('.py')):  # the whole scripts/ dir: steps.py's imports grow
            shutil.copy(os.path.join(here, name), os.path.join(accept, name))
        with open(os.path.join(accept, 'results.py'), 'a', encoding='utf-8') as f:
            f.write('\nvalidate = lambda path, role=None: None\nstructure_error = lambda path, role=None: None\n')
        case('negative control: an accept-all results.py lets steps.py next print verify',
             first_line(os.path.join(accept, 'steps.py')), 'verify L1')
        with open(builder, 'w', encoding='utf-8') as f:
            f.write('<!-- role=builder level=L2 model=opus effort=low -->\n## Status\ndone\n')
        case('steps.py next on a valid builder result prints verify L1',
             first_line(os.path.join(here, 'steps.py')), 'verify L1')


def _rule_proof_cases(case):
    """T-1271: `solo-report` as the solo runs it, on fixture reports against disposable repositories with a code diff, a
    text-only diff and no diff. Each want is (exit code, a phrase of stderr)."""
    good = '- a limit of 3 | selftest: four is refused | red: want 1, got 0\n'
    with tempfile.TemporaryDirectory(prefix='results-rules-') as tmp:
        git = lambda d, *a: subprocess.run(['git', '-C', d, '-c', 'user.name=t', '-c', 'user.email=t@t', *a],
                                           check=True, capture_output=True, text=True).stdout.strip()
        repos = {}
        for name, change in (('code', 'sub/a.py'), ('new', 'sub/new.py'), ('text', 'agents/a.md'), ('docs', 'docs/a.json'), ('same', None)):
            d = repos[name] = os.path.join(tmp, name)
            for f in ('sub/a.py', 'agents/a.md', 'docs/a.json'):
                os.makedirs(os.path.dirname(os.path.join(d, f)), exist_ok=True)
                with open(os.path.join(d, f), 'w', encoding='utf-8') as fh:
                    fh.write('1\n')
            git(d, 'init', '-q')
            git(d, 'add', '-A')
            git(d, 'commit', '-q', '-m', 'base')
            if change:
                with open(os.path.join(d, change), 'w', encoding='utf-8') as fh:
                    fh.write('2\n')
        bases = {n: git(d, 'rev-parse', 'HEAD') for n, d in repos.items()}
        handoff, report = os.path.join(tmp, 'handoff.md'), os.path.join(tmp, 'report.md')
        with open(handoff, 'w', encoding='utf-8') as fh:
            fh.write('## Acceptance criteria\n- [ ] `python3 a.py check` exits 0\n')

        def run(section, repo='code', base=True, root=None, cwd=tmp, head='files: a.py\n- `python3 a.py check` exit 0\n'):
            with open(report, 'w', encoding='utf-8') as fh:
                fh.write(head + section)
            cmd = [sys.executable, os.path.abspath(__file__), 'solo-report', report, '--handoff', handoff]
            cmd += ['--base', bases[repo] if base is True else base] if base else []
            cmd += ['--root', root or repos[repo]] if root != '' else []
            p = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
            return p.returncode, p.stderr

        def check(name, got, rc, phrase=''):
            ok = got[0] == rc and (phrase in got[1] if phrase else not got[1])
            case('T-1271 ' + name, True if ok else got, True)

        sec = RULE_PROOFS + '\n'
        missing, shape, how = 'the diff touches code (sub/a.py)', 'rule proof without a rule, a case and a red run', '`- <rule> | <case> | red: '
        check('complete: a rule line passes on a code diff', run(sec + good + 'verify: needed\n'), 0)
        check('complete: a `*` bullet, an indented one and a field holding ` | ` pass', run(sec + '* a | b | c | red: x | y\n  ' + good), 0)
        check('missing: a code diff with no section is refused', run('verify: needed\n'), 1, missing)
        check('missing: the refusal says how to fix it', run(''), 1, how)
        check('missing: refused without a verify: needed line too', run('verify: skipped (tests-gate)\n'), 1, missing)
        check('missing: a new untracked code file counts', run('', 'new'), 1, 'the diff touches code (sub/new.py)')
        check('missing: --root below the top level still reads the whole diff', run('', 'new', root=os.path.join(repos['new'], 'agents')), 1, 'sub/new.py')
        check('missing: without --root the current directory is read', run('', root='', cwd=repos['code']), 1, missing)
        check('both defects are printed: the span line', run('verify: needed\n', head=''), 1, 'without an exit-code line')
        check('both defects are printed: the section', run('verify: needed\n', head=''), 1, missing)
        check('none: with a reason passes', run(sec + 'none: a rename\n'), 0)
        check('none: as a bullet passes', run(sec + '- none: a rename\n* none: generated files\n'), 0)
        check('none: without a reason is refused', run(sec + 'none:\n'), 1, '`none:` without a reason')
        check('none: with only punctuation is refused', run(sec + '- none: -\n'), 1, '`none:` without a reason')
        check('none: beside a rule is refused', run(sec + good + 'none: a rename\n'), 1, 'both rules and `none:`')
        check('an empty section is refused', run(sec + 'later\n'), 1, 'no rule and no `none:`')
        for end in ('## Open\n', '# Open\n'):
            check(f'the section ends at {end.strip()}', run(sec + good + end + '- not a rule\n'), 0)
            check(f'a rule after {end.strip()} does not count', run(sec + end + good), 1, 'no rule and no `none:`')
        for name, line in (('no case', '- a limit | red: x'), ('an empty rule', '-  | b | red: x'), ('an empty case', '- a |  | red: x'),
                           ('an empty red run', '- a | b | red: -'), ('a run that stayed green', '- a | b | green'),
                           ('a `*` bullet with no case', '* a limit'), ('an indented bullet with no case', '  - a limit')):
            check(f'a rule line with {name} is refused beside a good one', run(sec + good + line + '\n'), 1, shape)
        check('text-only: a role text diff needs no section', run('', 'text'), 0)
        check('text-only: a docs or record diff needs no section', run('', 'docs'), 0)
        check('text-only: a section that is there is still judged', run(sec + 'none:\n', 'text'), 1, '`none:` without a reason')
        check('no diff at all is refused, not taken for text', run('', 'same'), 1, 'no changes against')
        check('an unknown base is refused', run('', base='nope'), 1, 'cannot read the diff')
        check('a root outside git is refused', run('', root=tmp), 1, 'is not in a git repository')
        check('an older report with no section and no --base passes with a note', run('', base=None), 0, 'note: no --base')
        check('without --base a good section passes with no note', run(sec + good, base=None), 0)
        check('without --base a section is still judged', run(sec + 'none:\n', base=None), 1, '`none:` without a reason')
        for first in ('blocked: which limit?', 'already fixed: a.py:3'):
            check(f'a report that starts `{first.split(":")[0]}:` needs no section', run('', head=f'\n{first}\n'), 0)
        check('control: `blocked:` below the first line does not excuse it', run('blocked: x\n'), 1, missing)


def selftest():
    misses = []
    tmp = tempfile.mkdtemp(prefix='results-selftest-')

    def write(name, text):
        p = os.path.join(tmp, name)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(text)
        return p

    def head(role, extra=''):
        return f'<!-- role={role} level=L2 model=sonnet effort=medium{extra} -->\n'

    def case(name, got, want):
        if got == want:
            print(f'ok: {name}')
        else:
            misses.append(name)
            print(f'MISS: {name}: got {got!r}, want {want!r}', file=sys.stderr)

    bodies = {
        'builder': '## Status\ndone\n\n## Changes\na.py\n\n## Checks\nx: ok\n\n## Notes\nNone\n',
        'verifier': '## Verdict\npass\n\n## Criteria\n- #1 ok: pass. Evidence: ok\n\n## Out of scope changes\nNone\n\n## For the next attempt\nNone\n',
        'plan-reviewer': '## Verdict\nreplan\n\n## Findings\n- x\n\n## Missing decisions\nNone\n',
        'planner': '## Goal\ng\n\n## Step 1: a\ndo\n\n## Step 2: b\ndo\n\n## Assumptions\n- a\n\n## Risks\n- r\n',
        'researcher': '## Answer\na\n\n## Findings\nf\n\n## Conflicts and gaps\nNone\n\n## Carry forward\n- x\n',
        'scout': '## Map\nm\n\n## Entry points\ne\n\n## Not found\nNone\n\n## Carry forward\n- x\n',
        'archaeologist': '## Summary\ns\n\n## Decisions\nd\n\n## Landmines\nl\n\n## Inferred\ni\n\n## Carry forward\n- x\n',
        'architect': '## Approach\na\n\n## Interfaces\ni\n\n## Constraints and assumptions\nc\n\n'
                     '## Rejected alternatives\nr\n\n## Risks\nr\n\n## Carry forward\n- x\n',
        'solo': '## Output\nfiles: x\nverify: skipped\n',
        'ui-designer': '## Mode\nplan\n\n## Decisions\nd\n\n## Findings\nNone\n\n## Changes\nNone\n\n'
                       '## Context used\n- tokens.css\n\n## Carry forward\n- x\n',
        'filer': '## Warnings\nNone\n\n## PR title\nt\n\n## PR body\nb\n\n## Changelog entry\nc\n\n## Follow-ups\nNone\n',
    }
    case('the schema covers the eleven roles', set(bodies), set(ROLES))
    for role, body in bodies.items():
        case(f'a valid {role} result passes', validate(write(f'{role}-ok.md', head(role) + body)), None)
        case(f'a valid {role} result passes with --role', validate(write(f'{role}-ok2.md', head(role) + body), role), None)
    case('a header with shared_with_builder=yes passes',
         validate(write('shared.md', head('verifier', ' shared_with_builder=yes') + '## Verdict\nfail\n')), None)
    case('only the key section is required (verifier)', validate(write('only-v.md', head('verifier') + '## Verdict\npass\n')), None)
    for role in ('builder', 'verifier'):
        key = SCHEMA[role]['key']
        case(f'{role} accepts inherited red: test_a',
             validate(write(f'{role}-inh.md', head(role) + f'## {key}\ninherited red: test_a\n')), None)
        case(f'{role} rejects bare inherited red',
             validate(write(f'{role}-bare.md', head(role) + f'## {key}\ninherited red\n')),
             f'## {key} first line "inherited red" is not one of {displays(role)}')
    env = 'profile: 0.25.0+abcdef012345\n'
    case('a valid profile envelope before a valid scout body passes', validate(write('env-ok.md', head('scout') + env + '\n## Map\n- a:1: x\n')), None)
    case('a valid envelope does not excuse a missing key section',
         validate(write('env-nokey.md', head('scout') + env + '## Entry points\nx\n')), 'lacks ## Map')
    case('a valid envelope does not excuse a misordered body',
         validate(write('env-order.md', head('scout') + env + '## Not found\nNone\n## Map\n- a:1: x\n')), '## Not found comes before ## Map')
    case('a malformed envelope is rejected', validate(write('env-bad.md', head('scout') + 'profile:\n## Map\n- a:1: x\n')), ENVELOPE_REASON)
    case('a value is read case-insensitively', validate(write('upper.md', head('builder') + '## Status\nDone\n')), None)
    case('a missing builder Status fails',
         validate(write('nostatus.md', head('builder') + '## Changes\na\n')),
         'lacks ## Status (done|blocked|inherited red: <tests>)')
    case('a missing ui-designer Mode fails',
         validate(write('nomode.md', head('ui-designer') + '## Decisions\nd\n')),
         'lacks ## Mode (plan|review|generate|blocked: <question>)')
    case('ui-designer accepts blocked: <question>',
         validate(write('ui-blocked.md', head('ui-designer') + '## Mode\nblocked: which surface is this for?\n')), None)
    uhead = head('ui-designer') + '## Mode\nreview\n\n'
    blocking = '## Findings\n- a.css:3: blocking: no focus ring: add :focus-visible. Rule: ui#states\n'
    case('a ui-designer review with Verdict changes-required and a blocking finding validates',
         validate(write('ui-rev-ok.md', uhead + '## Verdict\nchanges-required\n\n' + blocking
                        + '\n## Guidance gaps\nNone\n')), None)
    case('a ui-designer review with no Verdict is refused',
         validate(write('ui-rev-nov.md', uhead + blocking)), 'review mode lacks ## Verdict (pass|pass-with-notes|changes-required)')
    case('a ui-designer review with Verdict maybe is refused',
         validate(write('ui-rev-maybe.md', uhead + '## Verdict\nmaybe\n')),
         '## Verdict first line "maybe" is not one of pass|pass-with-notes|changes-required')
    case('a ui-designer review with Verdict pass beside a blocking finding is refused',
         validate(write('ui-rev-pass.md', uhead + '## Verdict\npass\n\n' + blocking)),
         '## Verdict pass beside a blocking finding (want changes-required)')
    case('a ui-designer review with Verdict pass-with-notes and advisory findings validates',
         validate(write('ui-rev-notes.md', uhead + '## Verdict\npass-with-notes\n\n## Findings\n- a.css:3: advisory: x: y. '
                        'Rule: gap (proposed: "z")\n\n## Guidance gaps\n- z\n')), None)
    case('a ui-designer plan result with no Verdict validates',
         validate(write('ui-plan-nov.md', head('ui-designer') + '## Mode\nplan\n\n## Findings\nNone\n')), None)
    case('a ui-designer Verdict after Findings is refused',
         validate(write('ui-rev-order.md', uhead + blocking + '\n## Verdict\nchanges-required\n')),
         '## Findings comes before ## Verdict')
    case('a missing scout Map fails', validate(write('nomap.md', head('scout') + '## Entry points\ne\n')), 'lacks ## Map')
    case('an empty planner Goal body passes', validate(write('emptygoal.md', head('planner') + '## Goal\n\n## Risks\nr\n')), None)
    for role in ('builder', 'verifier', 'plan-reviewer', 'ui-designer'):
        key = SCHEMA[role]['key']
        case(f'{role} rejects maybe',
             validate(write(f'{role}-maybe.md', head(role) + f'## {key}\nmaybe\n')),
             f'## {key} first line "maybe" is not one of {displays(role)}')
    case('a result with no header fails', validate(write('nohead.md', '## Status\ndone\n'), 'builder'), HEADER_REASON)
    case('a header without level= fails',
         validate(write('nolevel.md', '<!-- role=builder model=sonnet effort=low -->\n## Status\ndone\n')), HEADER_REASON)
    case('headerless: a body without a header passes with --role',
         validate(write('hl-ok.md', '## Verdict\npass\n'), 'verifier', headerless=True), None)
    case('headerless: a body without a header still fails the key rule',
         validate(write('hl-bad.md', '## Criteria\n1. x\n'), 'verifier', headerless=True),
         'lacks ## Verdict (pass|fail|inherited red: <tests>)')
    case('headerless: a body with a bad value still fails', validate(write('hl-val.md', '## Verdict\nmaybe\n'), 'verifier', headerless=True),
         f'## Verdict first line "maybe" is not one of {displays("verifier")}')
    case('headerless: --headerless without --role fails', validate(write('hl-norole.md', '## Verdict\npass\n'), None, headerless=True),
         '--headerless needs --role')
    case('headerless: a file that has a header is still checked as before',
         validate(write('hl-head.md', head('builder') + '## Status\ndone\n'), 'verifier', headerless=True),
         'header role=builder does not match --role verifier')
    case('without --headerless a body with no header still fails (negative control)',
         validate(write('hl-neg.md', '## Verdict\npass\n'), 'verifier'), HEADER_REASON)
    hl = subprocess.run([sys.executable, os.path.abspath(__file__), 'validate', write('hl-cli.md', '## Verdict\npass\n'),
                         '--role', 'verifier', '--headerless'], capture_output=True, text=True)
    case('headerless: the validate command line accepts the flag', hl.returncode, 0)
    case('an empty file fails', validate(write('empty.md', ''), 'scout'), 'empty result')
    case('a whitespace-only file fails', validate(write('blank.md', '\n  \n'), 'scout'), 'empty result')
    case('a missing file fails', validate(os.path.join(tmp, 'absent.md')), 'no such file')
    case('an unknown header role fails',
         validate(write('unk.md', head('poet') + '## Status\ndone\n')), 'unknown role poet in header')
    case('a role mismatch fails',
         validate(write('mismatch.md', head('builder') + '## Status\ndone\n'), 'verifier'),
         'header role=builder does not match --role verifier')
    case('a verifier with Criteria before Verdict fails',
         validate(write('order-v.md', head('verifier') + '## Criteria\nx\n\n## Verdict\npass\n')),
         '## Criteria comes before ## Verdict')
    case('a builder with Checks before Changes fails',
         validate(write('order-b.md', head('builder') + '## Status\ndone\n\n## Checks\nx\n\n## Changes\ny\n')),
         '## Checks comes before ## Changes')
    case('structure_error ignores a missing builder Status',
         structure_error(write('se-b.md', head('builder') + '## Changes\na\n\n## Notes\nn\n')), None)
    case('structure_error ignores a disallowed builder Status',
         structure_error(write('se-b2.md', head('builder') + '## Status\nmaybe\n')), None)
    case('structure_error still reports a planner missing Goal',
         structure_error(write('se-p.md', head('planner') + '## Assumptions\na\n')), 'lacks ## Goal')
    case('structure_error still enforces order',
         structure_error(write('se-o.md', head('builder') + '## Notes\nn\n\n## Changes\nc\n')), '## Notes comes before ## Changes')
    kv_v = key_value(write('kv-v.md', '## Verdict\npass\n'), 'verifier')
    kv_b = key_value(write('kv-b.md', '## Status\ninherited red: t\n'), 'builder')
    case('key_value reads the key value of a headerless result', (kv_v, kv_b), ('pass', 'inherited'))
    case('key_value returns None for a missing file', key_value(os.path.join(tmp, 'absent.md'), 'builder'), None)
    case('key_value returns None for a disallowed value', key_value(write('kv-x.md', '## Status\nmaybe\n'), 'builder'), None)
    case('key_value returns None for an unknown role', key_value(write('kv-u.md', '## Status\ndone\n'), 'poet'), None)
    case('schema prints the plan-reviewer line',
         schema_lines('plan-reviewer'), ['plan-reviewer\tVerdict\tpass|replan|blocked\tVerdict|Findings|Missing decisions'])
    case('schema prints - for a role with no allowed set', schema_lines('scout'),
         ['scout\tMap\t-\tMap|Entry points|Not found|Carry forward'])
    case('a scout result without ## Carry forward passes',
         validate(write('cf-none.md', head('scout') + '## Map\nm\n\n## Entry points\ne\n\n## Not found\nNone\n')), None)
    case('a scout result with ## Carry forward before ## Map fails',
         validate(write('cf-order.md', head('scout') + '## Carry forward\n- x\n\n## Map\nm\n')),
         '## Carry forward comes before ## Map')

    # T-0408: a verifier may hold a declared criterion (unmet-dependency or deferred); the Verdict stays fail
    vhead = head('verifier')
    held = '## Criteria\n- #4 `test -s out`: deferred integration. Evidence: out/ is absent\n\n'
    case('a verifier result with a ## Notes section validates',
         validate(write('notes-ok.md', vhead + '## Verdict\npass\n\n## Criteria\n- #1 `t`: pass. Evidence: e\n\n## For the next attempt\nNone\n\n## Notes\n- a.py:3 em dash in a comment\n')), None)
    case('Notes before For the next attempt fails',
         validate(write('notes-order.md', vhead + '## Verdict\npass\n\n## Notes\n- x\n\n## For the next attempt\nNone\n')),
         '## Notes comes before ## For the next attempt')
    case('a verdict pass with notes is still refused',
         validate(write('pass-notes.md', vhead + '## Verdict\npass with notes\n\n## Notes\n- x\n')) is not None, True)
    case('a held criterion under Verdict fail validates',
         validate(write('held-ok.md', vhead + '## Verdict\nfail\n\n' + held + '## For the next attempt\ndeferred: integration\n')), None)
    case('an unmet-dependency criterion under Verdict fail validates',
         validate(write('unmet-ok.md', vhead + '## Verdict\nfail\n\n## Criteria\n- #1 `t`: unmet-dependency T-0307. '
                        'Evidence: T-0307 is ready\n')), None)
    case('Verdict pass with a deferred criterion is refused',
         validate(write('held-pass.md', vhead + '## Verdict\npass\n\n' + held)),
         '## Verdict pass but #4 is deferred integration')
    case('Verdict pass with an unmet-dependency criterion is refused',
         validate(write('unmet-pass.md', vhead + '## Verdict\npass\n\n## Criteria\n- #1 `t`: unmet-dependency T-0307. '
                        'Evidence: e\n')), '## Verdict pass but #1 is unmet-dependency T-0307')
    case('Verdict pass with a fail criterion line is refused',
         validate(write('fail-pass.md', vhead + '## Verdict\npass\n\n## Criteria\n- #2 `t`: fail. Evidence: e\n')),
         '## Verdict pass but #2 is fail')
    case('a held criterion with no #ref is refused',
         validate(write('held-noref.md', vhead + '## Verdict\nfail\n\n## Criteria\n- `t`: deferred integration. '
                        'Evidence: e\n')), 'held criterion needs its #<ref>')
    case('a held criterion with no evidence text is refused',
         validate(write('held-noev.md', vhead + '## Verdict\nfail\n\n## Criteria\n- #3 `t`: deferred integration. '
                        'Evidence:\n')), 'held criterion #3 needs Evidence text')
    case('deferred with no owner token is an ordinary line, not held',
         validate(write('def-noowner.md', vhead + '## Verdict\nfail\n\n## Criteria\n- #3 `t`: deferred. Evidence: e\n')), None)
    case('T-1187: Verdict pass beside an unparsed `fail: exit 1` criterion bullet fails',
         validate(write('pass-unparsed.md', vhead + '## Verdict\npass\n\n## Criteria\n- #1 export: fail: exit 1\n')),
         '## Verdict pass beside the unparsed ## Criteria line "- #1 export: fail: exit 1" (want `<criterion>: <state>. Evidence: <text>`)')
    case('T-1187: Verdict pass beside a numbered placeholder bullet `1. ok` fails',
         validate(write('pass-placeholder.md', vhead + '## Verdict\npass\n\n## Criteria\n1. ok\n')) is not None, True)
    case('T-1187: checked_verdict reads a contradicted pass as invalid, a valid pass as pass, a missing verdict as None',
         [checked_verdict(write('cv-bad.md', vhead + '## Verdict\npass\n\n## Criteria\n- #1 e: fail. Evidence: x\n')),
          checked_verdict(write('cv-ok.md', vhead + '## Verdict\npass\n\n## Criteria\n- #1 e: pass. Evidence: x\n')),
          checked_verdict(write('cv-none.md', vhead + '## Verdict\n\n## Criteria\n- #1 e: pass. Evidence: x\n')),
          checked_verdict(write('cv-fail.md', vhead + '## Verdict\nfail\n\n## Criteria\n- #1 e: fail: x\n'))],
         [INVALID, 'pass', None, 'fail'])
    rv = '## Verdict\npass\n\n## Criteria\n- a note\n'
    case('T-1252: recorded_verdict reads a headered pass with an unparsed line as invalid, a headerless one by its headline',
         [recorded_verdict(write('rv-head.md', vhead + rv)), recorded_verdict(write('rv-bare.md', rv)),
          checked_verdict(write('rv-bare.md', rv)), recorded_verdict(write('rv-fail.md', rv.replace('pass', 'fail'))),
          recorded_verdict(write('rv-empty.md', '')), recorded_verdict(write('rv-bare.md', rv) + '.absent')],
         [INVALID, 'pass', INVALID, 'fail', None, None])
    pv = vhead + '## Verdict\npass\n\n## Criteria\n'
    for text, want in ((None, None), ('', None), ('\n\n', None), ('None\n', []), ('- None.\n', []), ('`none`\n', []), ('None of the tests\n', ['None of the tests']),
                       ('- a.py: a gone test\n- b.sh: a limit\n', ['- a.py: a gone test', '- b.sh: a limit'])):
        body = bodies['verifier'].replace('\n## For the next', ('' if text is None else f'\n## Loosened checks\n{text}') + '\n## For the next')
        p = write('loosened.md', head('verifier') + body)
        case(f'T-1297: loosened_checks of a section {text!r}, in a result that stays valid', (loosened_checks(p), validate(p, 'verifier')), (want, None))
    case('T-1297: loosened_checks of no file', loosened_checks(os.path.join(tmp, 'gone.md')), None)
    case('T-1229: a pass whose criterion has indented evidence bullets reads as pass',
         checked_verdict(write('nested-ok.md', pv + '- #1 a: pass. Evidence: ok\n  - cmd: foo\n    - exit 0\n- #2 b: pass. Evidence: ok\n')),
         'pass')
    case('T-1229: a column-0 unparsed bullet still makes the pass invalid, indented evidence or not',
         [checked_verdict(write('nested-col0.md', pv + '- #1 a: pass. Evidence: ok\n- cmd: foo\n')),
          checked_verdict(write('nested-col0b.md', pv + '- #1 a: pass. Evidence: ok\n- cmd: foo\n  - more\n'))],
         [INVALID, INVALID])
    case('T-1229: an indented bullet with no parsed criterion above it still makes the pass invalid',
         [checked_verdict(write('nested-orphan.md', pv + '  - cmd: foo\n- #1 a: pass. Evidence: ok\n')),
          checked_verdict(write('nested-sibling.md', pv + '  - #1 a: pass. Evidence: ok\n  - cmd: foo\n'))],
         [INVALID, INVALID])
    fails = ['- fail: exit 1', '- #2 `x.py::t`: fail', '- cmd: foo: fail', '- **fail**', '- result: `fail`', '- exit 1, fail',
             '- exit 1 - fail', '- FAIL']
    oks = ['- note: fail-closed path ok', '- 0 failed, 3 pass', '- note: fail_x ok', '- cmd: pytest test_fail.py',
           '- the mutation made the selftest fail as expected']
    case('T-1229: an indented bullet that states a fail still makes the pass invalid',
         [checked_verdict(write(f'nested-fail{i}.md', pv + '- #1 a: pass. Evidence: ok\n  ' + b + '\n')) for i, b in enumerate(fails)],
         [INVALID] * len(fails))
    case('T-1229: indented evidence with failed, fail-closed or fail_x words stays a pass',
         [checked_verdict(write(f'nested-ok{i}.md', pv + '- #1 a: pass. Evidence: ok\n  ' + b + '\n')) for i, b in enumerate(oks)],
         ['pass'] * len(oks))
    case('an old result with only pass lines validates',
         validate(write('old-pass.md', vhead + '## Verdict\npass\n\n## Criteria\n- `a`: pass. Evidence: e\n- `b`: pass. '
                        'Evidence: e\n\n## Out of scope changes\nNone\n')), None)
    case('an old result with a fail line under Verdict fail validates',
         validate(write('old-fail.md', vhead + '## Verdict\nfail\n\n## Criteria\n- `a`: pass. Evidence: e\n- `b`: fail. '
                        'Evidence: e\n')), None)
    case('criteria_states reads a qualified ref and a held state',
         [(c['scope'], c['k'], c['state'], c['who']) for c in criteria_states(write(
             'cs.md', vhead + '## Verdict\nfail\n\n## Criteria\n- #step-1#4 `t`: deferred integration. Evidence: e\n'
                      '- #2 `u`: pass. Evidence: e\n'))],
         [('step-1', 4, 'deferred', 'integration'), (None, 2, 'pass', '')])
    case('settled_refs reads the ## Settles list',
         settled_refs(write('st.md', vhead + '## Verdict\npass\n\n## Settles\n- step-1#4\n- ticket#2\n- not a ref\n')),
         [('step-1', 4), ('ticket', 2)])
    case('structure_error ignores the criteria rule',
         structure_error(write('se-held.md', vhead + '## Verdict\npass\n\n' + held)), None)
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, 'results.py'), encoding='utf-8') as f:
        src = f.read()
    stub = os.path.join(tmp, 'nocrit.py')
    with open(stub, 'w', encoding='utf-8') as f:
        cut = src.rindex('\nif __name__')
        f.write(src[:cut] + '\n_criteria_error = lambda lines: None\n' + src[cut:])
    p = subprocess.run([sys.executable, stub, 'validate', os.path.join(tmp, 'held-pass.md')], capture_output=True, text=True)
    case('negative control: a results.py with the criteria rule removed validates Verdict pass with a deferred line',
         p.returncode, 0)
    with open(stub, 'w', encoding='utf-8') as f:
        f.write(src[:cut] + '\n_ui_review_error = lambda lines: None\n' + src[cut:])
    p = subprocess.run([sys.executable, stub, 'validate', os.path.join(tmp, 'ui-rev-pass.md')], capture_output=True, text=True)
    case('negative control: a results.py with the ui review rule removed validates Verdict pass beside a blocking finding',
         p.returncode, 0)

    # solo report detect rule (T-0471): verify: needed needs one exit-code line per criterion span.
    ho = ('## Acceptance criteria\n- [ ] `python3 a.py check` exits 0\n- [ ] `python3 b.py selftest` exits 0\n'
          '\n## Notes\n- `python3 c.py not-a-criterion` is prose\n```\n- [ ] `python3 fenced.py x`\n```\n')
    sp = criterion_spans(ho)
    case('criterion_spans reads the criteria bullets and skips prose and fences',
         sp, ['python3 a.py check', 'python3 b.py selftest'])
    full = 'files: x\n- `python3 a.py check` exit 0\n- `python3 b.py selftest` exit 0\nverify: needed\n'
    case('a verify: needed report with an exit-code line per span passes', solo_report_error(full, sp), None)
    case('a report with no verify: needed line passes without exit-code lines',
         solo_report_error('files: x\nverify: skipped (docs/records only; docs_check green)\n', sp), None)
    short = 'files: x\n- `python3 a.py check` exit 0\nverify: needed\n'
    case('observed red: a verify: needed report missing one span line is flagged',
         solo_report_error(short, sp) is not None and 'b.py selftest' in solo_report_error(short, sp), True)
    para = 'files: x\n- `python3 a.py check` exit 0\n- `python3 b.py` exit 0\nverify: needed\n'
    case('observed red: a paraphrased span (not verbatim) is flagged', solo_report_error(para, sp) is not None, True)
    host = 'files: x\n- `python3 a.py check` exit 0\n- `python3 b.py selftest` not run (host sandbox)\nverify: needed\n'
    case('T-0779: a span reported not run (host sandbox) beside verify: needed passes', solo_report_error(host, sp), None)
    bare = 'files: x\n- `python3 a.py check` exit 0\n- `python3 b.py selftest` not run\nverify: needed\n'
    case('T-0779 control: a bare not run without (host sandbox) is flagged', solo_report_error(bare, sp) is not None, True)
    noexit = 'files: x\n- `python3 a.py check` ok\n- `python3 b.py selftest` ok\nverify: needed\n'
    case('observed red: span lines with no exit code are flagged', solo_report_error(noexit, sp) is not None, True)
    rp, hp = write('solo-report.md', short), write('solo-handoff.md', ho)
    p = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results.py'),
                        'solo-report', rp, '--handoff', hp], capture_output=True, text=True)
    case('solo-report exits 1 on the short report and names the span', (p.returncode, 'b.py selftest' in p.stderr), (1, True))
    rp = write('solo-report-ok.md', full)
    p = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results.py'),
                        'solo-report', rp, '--handoff', hp], capture_output=True, text=True)
    case('solo-report exits 0 on the full report', p.returncode, 0)
    _rule_proof_cases(case)

    for name in os.listdir(tmp):
        os.remove(os.path.join(tmp, name))
    os.rmdir(tmp)
    _steps_cases(case)
    if misses:
        print(f'results selftest: FAIL ({len(misses)} missed: {", ".join(misses)})', file=sys.stderr)
        return 1
    print('results selftest: PASS')
    return 0


def main(argv):
    ap = argparse.ArgumentParser(prog='results.py', description='Role result schema and validator.')
    sub = ap.add_subparsers(dest='cmd', required=True)
    v = sub.add_parser('validate', help='validate one result file')
    v.add_argument('file')
    v.add_argument('--role', choices=ROLES)
    v.add_argument('--headerless', action='store_true',
                   help='the file has no <!-- role=... --> header yet (dispatch.py record adds it); needs --role')
    s = sub.add_parser('schema', help='print the schema table')
    s.add_argument('--role', choices=ROLES)
    k = sub.add_parser('key', help='print the key section of a role')
    k.add_argument('role', choices=ROLES)
    r = sub.add_parser('solo-report', help='check a solo report that says verify: needed against its handoff')
    r.add_argument('report')
    r.add_argument('--handoff', required=True)
    r.add_argument('--base', help='the commit the build started from; without it a missing Rule proofs section is not refused')
    r.add_argument('--root', default='.', help='the tree the change is in (default: the current directory)')
    sub.add_parser('selftest', help='run the selftest')
    a = ap.parse_args(argv)
    if a.cmd == 'validate':
        reason = validate(a.file, a.role, a.headerless)
        if reason is None:
            return 0
        print(f'results.py: {a.file}: {reason}', file=sys.stderr)
        return 1
    if a.cmd == 'schema':
        print('\n'.join(schema_lines(a.role)))
        return 0
    if a.cmd == 'key':
        print(SCHEMA[a.role]['key'])
        return 0
    if a.cmd == 'solo-report':
        with open(a.report, encoding='utf-8') as f, open(a.handoff, encoding='utf-8') as h:
            text = f.read()
            reasons = [e for e in (solo_report_error(text, criterion_spans(h.read())), rule_proofs_error(text, a.base, a.root)) if e]
        for reason in reasons:
            print(f'results.py: {a.report}: {reason}', file=sys.stderr)
        if not a.base and RULE_PROOFS not in text:
            print('results.py: note: no --base, so the diff was not read for rules to prove', file=sys.stderr)
        return 1 if reasons else 0
    return selftest()


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

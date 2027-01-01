#!/usr/bin/env python3
"""Checks an app against four rules of app-as-cli. Standard library only.

Usage: check_app.py <app.json>           check the app; exit 0 pass, 1 a finding, 2 the input is refused
       check_app.py <app.json> --cli PROGRAM [ARG ...]   also execute PROGRAM with those arguments and --help
       check_app.py --prove <app.json>   plant faults in a copy of the input; exit 0 when each one turns its check red,
                                         1 when a check stays green, 2 the input is refused

The project writes app.json: its commands, its surfaces (the ways in), a runner and its write calls. The format, the
runner's answers and the limits: references/checker.md. Paths in app.json start at its own folder.
"""
import copy
import glob
import json
import os
import re
import signal
import subprocess
import sys
import tempfile

EFFECTS = ('read', 'view', 'edit', 'file', 'external')
READS = ('read', 'view')
PROTECTIONS = ('ask', 'refuse', 'copy')
PLANT = 'planted.fault'  # a name that no project uses


class Refused(Exception):
    """The input is wrong; the message starts with the field."""


class Failed(Exception):
    """The runner did not give one good answer per line."""


# The input -----------------------------------------------------------------------------------

def is_text(value):
    return isinstance(value, str) and value.splitlines() == [value] and bool(value.strip())


def is_texts(value):
    return isinstance(value, list) and bool(value) and all(is_text(v) for v in value)


def is_objects(value):
    return isinstance(value, list) and all(isinstance(v, dict) for v in value)


TEXT = 'one line of text', is_text
TEXTS = 'a list of texts that is not empty', is_texts
OBJECT = 'an object', lambda value: isinstance(value, dict)
OBJECTS = 'a list of objects that is not empty', lambda value: is_objects(value) and bool(value)


def need(holder, field, kind, where='', optional=False):
    """The field's value when it is of its kind; a refusal that names the field when it is not."""
    words, good = kind
    value = holder.get(field)
    if value is None and optional:
        return None
    if not good(value):
        found = 'it is missing' if value is None else 'found ' + json.dumps(value)[:80]
        raise Refused(f'{where}{field}: needs {words}; {found}')
    return value


def one_of(words):
    return 'one of ' + ', '.join(words), lambda value: value in words


def read_input(path):
    try:
        with open(path, encoding='utf-8') as fh:
            app = json.load(fh)
    except (OSError, ValueError) as error:
        raise Refused(f'{path}: cannot be read as JSON: {error}')
    if not isinstance(app, dict):
        raise Refused(f'{path}: needs an object with commands, surfaces, runner and writes')
    names = set()
    for i, command in enumerate(need(app, 'commands', OBJECTS)):
        at = f'commands[{i}].'
        name = need(command, 'name', TEXT, at)
        if name in names:
            raise Refused(f'{at}name: {name} is there twice')
        names.add(name)
        need(command, 'effect', one_of(EFFECTS), at)
        need(command, 'example', TEXT, at)
        need(command, 'setup', TEXTS, at, optional=True)
        need(command, 'undo', ('true or false', lambda value: isinstance(value, bool)), at)
        need(command, 'protection', one_of(PROTECTIONS), at, optional=True)
        arguments = need(need(command, 'input', OBJECT, at), 'properties', OBJECT, at + 'input.')
        for argument in arguments:
            inside = f'{at}input.properties.{argument}.'
            schema = need(arguments, argument, OBJECT, f'{at}input.properties.')
            need(schema, 'type', ('a type or a list of types', lambda value: is_text(value) or is_texts(value)), inside)
            need(schema, 'description', ('text', lambda value: isinstance(value, str)), inside, optional=True)
    for i, surface in enumerate(need(app, 'surfaces', OBJECTS)):
        at = f'surfaces[{i}].'
        need(surface, 'name', TEXT, at)
        need(surface, 'commands', TEXTS, at)
        left_out = need(surface, 'left_out', OBJECT, at, optional=True) or {}
        for name in left_out:
            need(left_out, name, ('a reason as text', lambda value: isinstance(value, str)), at + 'left_out.')
    runner = need(app, 'runner', OBJECT)
    need(runner, 'command', TEXTS, 'runner.')
    need(runner, 'undo', TEXT, 'runner.')
    need(runner, 'timeout', ('seconds from 1 to 3600', lambda value: type(value) in (int, float) and 1 <= value <= 3600),
         'runner.', optional=True)
    writes = need(app, 'writes', OBJECT)
    need(writes, 'calls', TEXTS, 'writes.')
    need(writes, 'files', TEXTS, 'writes.')
    for i, place in enumerate(need(writes, 'allowed', ('a list of objects', is_objects), 'writes.')):
        need(place, 'path', TEXT, f'writes.allowed[{i}].')
        need(place, 'reason', TEXT, f'writes.allowed[{i}].')
    app['path'] = os.path.abspath(path)
    return app


# The checks: each returns its findings and one line on what it covered ------------------------

def check_reach(app):
    findings = []
    names = [command['name'] for command in app['commands']]
    for surface in app['surfaces']:
        there, left_out = surface['commands'], surface.get('left_out') or {}
        for name in names:
            if name not in there and not left_out.get(name, '').strip():
                findings.append(f'{surface["name"]}: {name} is missing and no reason is written')
        for name in left_out:
            if name not in names:
                findings.append(f'{surface["name"]}: a reason is written for {name}, which is no command')
            elif name in there:
                findings.append(f'{surface["name"]}: a reason is written for {name}, which is there')
        for name in there:
            if name not in names:
                findings.append(f'{surface["name"]}: {name} is there and not in commands')
    return findings, f'{len(names)} commands on {len(app["surfaces"])} surfaces'


def session(app, lines):
    """Run the lines in one fresh session; the digest at the start and after each line."""
    runner = app['runner']
    seconds = runner.get('timeout') or 30
    try:
        done = subprocess.run(runner['command'], cwd=os.path.dirname(app['path']), input='\n'.join(lines) + '\n',
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding='utf-8', errors='replace',
                              timeout=seconds)
    except subprocess.TimeoutExpired:
        raise Failed(f'the runner took more than {seconds} seconds')
    except OSError as error:
        raise Failed(f'the runner did not start: {error}')
    answers = done.stdout.rstrip('\n').split('\n')
    end = f'exit {done.returncode}, last error line: {(done.stderr.strip().splitlines() or ["none"])[-1]}'
    digests = []
    for line, text in zip(['(start)'] + lines, answers):
        try:
            answer = json.loads(text)
        except ValueError:
            answer = None
        if not isinstance(answer, dict) or not isinstance(answer.get('ok'), bool):
            raise Failed(f'`{line}`: the runner answered {text[:80]!r}, which is no result ({end})')
        if not answer['ok']:
            raise Failed(f'`{line}` was refused: {answer.get("error")}')
        if not is_text(answer.get('digest')):
            raise Failed(f'`{line}`: the digest is empty')
        digests.append(answer['digest'])
    if len(answers) != len(lines) + 1:
        raise Failed(f'the runner gave {len(answers)} answers, and {len(lines) + 1} were due ({end})')
    if done.returncode:
        raise Failed(f'the runner took every line and then failed ({end})')
    return digests


def undo_fault(app, command):
    """What is wrong with this command's example and its undo, or None."""
    setup = command.get('setup') or []
    lines = setup + [command['example']] + ([app['runner']['undo']] if command['undo'] else [])
    try:
        digests = session(app, lines)
    except Failed as error:
        return str(error)
    before, after = digests[len(setup)], digests[len(setup) + 1]
    if not command['undo']:
        return None if before == after else f'its effect is {command["effect"]}, and its example changes the document'
    if before == after:
        return 'its example changes nothing'
    return None if digests[-1] == before else 'undo does not bring the digest back'


def check_undo(app):
    findings, undone, reads, protected = [], 0, 0, 0
    for command in app['commands']:
        if command['undo'] or command['effect'] in READS:
            undone, reads = undone + command['undo'], reads + (not command['undo'])
            fault = undo_fault(app, command)
        else:
            protected += 1
            fault = None if command.get('protection') else ('undo does not cover it and no protection is named: '
                                                            'ask, refuse or copy')
        if fault:
            findings.append(f'{command["name"]}: {fault}')
    if not undone:
        findings.append('no command has undo: true, so no undo was run')
    return findings, f'{undone} commands run and undone, {reads} reads run, {protected} not covered by undo'


def files_of(app, patterns):
    """Each pattern with the files it matches, without app.json, which holds every write call by name."""
    root = os.path.dirname(app['path'])
    found = {}
    for pattern in patterns:
        paths = glob.glob(os.path.join(glob.escape(root), pattern), recursive=True)
        found[pattern] = {os.path.relpath(p, root) for p in paths
                          if os.path.isfile(p) and os.path.abspath(p) != app['path']}
    return found


def check_writes(app):
    writes, root = app['writes'], os.path.dirname(app['path'])
    files = files_of(app, writes['files'])
    findings = [f'{pattern}: this pattern of writes.files matches no file' for pattern in files if not files[pattern]]
    allowed = set().union(*files_of(app, [place['path'] for place in writes['allowed']]).values())
    # A name ends where a word ends, so that `setItem` is not found in `resetItems`.
    calls = {call: re.compile((r'(?<![\w$])' if re.match(r'[\w$]', call) else '') + re.escape(call)
                              + (r'(?![\w$])' if re.search(r'[\w$]$', call) else '')) for call in writes['calls']}
    seen, every = set(), sorted(set().union(*files.values()))
    for path in every:
        with open(os.path.join(root, path), encoding='utf-8', errors='replace') as fh:
            for number, line in enumerate(fh, 1):
                for call in calls:
                    if calls[call].search(line):
                        seen.add(call)
                        if path not in allowed:
                            findings.append(f'{path}:{number}: {call} outside the places it is allowed')
    findings += [f'{call}: this write call is found nowhere in writes.files; is it a typing error?'
                 for call in calls if call not in seen]
    return findings, f'{len(calls)} write calls in {len(every)} files'


def check_words(app):
    """The list for a person: it never fails the app."""
    uses = {}
    for command in app['commands']:
        for argument, schema in command['input']['properties'].items():
            kind = schema['type'] if isinstance(schema['type'], list) else [schema['type']]
            facts = uses.setdefault(argument, {'type': {}, 'meaning': {}})
            facts['type'].setdefault(' or '.join(sorted(kind)), []).append(command['name'])
            meaning = ' '.join((schema.get('description') or '').split())
            if meaning:
                facts['meaning'].setdefault(meaning, []).append(command['name'])
    listed = [f'{argument}: another {fact}: ' + '; '.join(f'"{v}" in {", ".join(c)}' for v, c in values.items())
              for argument, facts in uses.items() for fact, values in facts.items() if len(values) > 1]
    return listed, f'{len(uses)} argument names'


def check_help(app, command):
    """Only an explicit command line can request this extra check."""
    findings = []
    seconds = 3
    # Files keep a noisy command out of memory and a child holding stdout open
    # cannot keep us waiting after its parent exits.
    with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            # Popen.__exit__ waits forever if both the group and the child deny the stop.
            proc = subprocess.Popen([*command, '--help'], cwd=folder, stdin=subprocess.DEVNULL,
                                    stdout=out, stderr=err, start_new_session=os.name == 'posix')
            try:
                status = proc.wait(timeout=seconds)
            except subprocess.TimeoutExpired:
                if os.name == 'posix':
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    except PermissionError:
                        if proc.poll() is None:
                            proc.kill()
                            proc.wait()
                            raise
                else:
                    proc.kill()
                proc.wait()
                findings.append(f'--help took more than {seconds} seconds')
            else:
                if status:
                    findings.append(f'--help exited with status {status}')
        except OSError as error:
            return [f'--help could not run: {error}'], 'command failed'
        if os.listdir(folder):
            findings.append('--help left files or folders behind')
        out.seek(0)
        err.seek(0)
        limit = 1024 * 1024
        text = out.read(limit + 1)
        # Ignore ANSI styling, including the final "m" immediately before a name.
        help_text = re.sub(r'\x1b\[[0-9;:]*m', '', text.decode('utf-8', errors='replace'))
        if len(text) > limit:
            findings.append('--help exceeded 1 MiB on standard output')
        elif not help_text.strip():
            findings.append('--help wrote only to standard error' if err.read(limit).strip() else '--help was empty')
        else:
            for entry in app['commands']:
                name = entry['name']
                if not re.search(r'(?<![\w.-])' + re.escape(name) + r'(?![\w-]|\.\w)', help_text):
                    findings.append(f'--help does not name {name}')
    return findings, f'{len(app["commands"])} command names'


CHECKS = {'reach': check_reach, 'undo': check_undo, 'writes': check_writes, 'words': check_words}


# The reports ----------------------------------------------------------------------------------

def not_checked(app):
    lines = ['Whether the commands and surfaces in the input are the ones the app has.',
             'Undo after other lines, redo, and any state but the one the setup makes.',
             'What the digest leaves out, and whether each run starts a fresh session.',
             'Writes under another spelling (an alias, a built name), and files that writes.files does not match.',
             'Whether any reason, protection or effect in the input is true, beyond the reads that were run.',
             'Every other part of app-as-cli: permissions, replay, dry runs, addressing.']
    for surface in app['surfaces']:
        for name, reason in (surface.get('left_out') or {}).items():
            lines.append(f'The reason why {surface["name"]} leaves out {name}: {reason}')
    for command in app['commands']:
        if not command['undo'] and command['effect'] not in READS:
            lines.append(f'{command["name"]} was not run. Its protection: {command.get("protection") or "none"}')
        silent = [argument for argument, schema in command['input']['properties'].items()
                  if not (schema.get('description') or '').strip()]
        if silent:
            lines.append(f'The meaning of {", ".join(silent)} in {command["name"]}: none is stated.')
    return lines


def show(out, lines):
    out.write('\n'.join(lines) + '\n')


def report(app, out, cli=None):
    lines, failed = [], False
    for name, check in CHECKS.items():
        findings, covered = check(app)
        if name == 'words':
            lines.append(f'words: {len(findings)} to read, this list does not fail ({covered})')
        else:
            failed = failed or bool(findings)
            lines.append(f'{name}: {"FAIL" if findings else "pass"} ({covered})')
        lines += ['  ' + finding for finding in findings]
    if cli:
        findings, covered = check_help(app, cli)
        failed = failed or bool(findings)
        lines.append(f'help: {"FAIL" if findings else "pass"} ({covered})')
        lines += ['  ' + finding for finding in findings]
    elif cli is not None:
        lines.append('help: not run (no --cli command)')
    show(out, lines + ['result: ' + ('FAIL' if failed else 'pass'), 'not checked:']
         + ['  ' + line for line in not_checked(app)])
    return int(failed)


def plants(app):
    """(check, the fault, the words of its own finding, the input without it, copies of the input with it).

    One copy is enough to show the fault; a later copy is tried when the one before does not."""
    def plant(check, fault, own, *changes, base=app):
        def copies():
            for change in changes:
                planted = copy.deepcopy(base)
                change(planted)
                yield planted
        return check, fault, own, base, copies()

    def command(effect='edit', **schema):
        return {'name': PLANT, 'effect': effect, 'example': PLANT, 'undo': False, 'input': {'properties': schema}}

    def undo_line(line):
        return lambda a: a['runner'].update(undo=line)

    yield plant('reach', 'a command that no surface has', f'{PLANT} is missing',
                lambda a: a['commands'].append(command()))
    yield plant('reach', 'a reason for a command that does not exist', f'{PLANT}, which is no command',
                lambda a: a['surfaces'][0].update(left_out=dict(a['surfaces'][0].get('left_out') or {}, **{PLANT: 'planted'})))
    covered = [c for c in app['commands'] if c['undo']]
    one = dict(app, commands=covered[:1])  # one command is enough, and a session can be slow
    yield plant('undo', 'a command with neither undo nor protection', f'{PLANT}: undo does not cover it',
                lambda a: a['commands'].append(command()), base=one)
    if covered:
        yield plant('undo', 'an example that is no command', f'`{PLANT}` was refused',
                    lambda a: a['commands'][0].update(example=PLANT), base=one)
        # A line that runs and does not undo: a read, or another example when no read runs here.
        lines = [c['example'] for c in app['commands'] if c['effect'] in READS] + [c['example'] for c in covered]
        yield plant('undo', 'an undo line that does not undo', 'undo does not bring the digest back',
                    *map(undo_line, lines), base=one)
        yield plant('undo', 'an edit that is declared a read', 'its example changes the document',
                    lambda a: a['commands'][0].update(effect='read', undo=False), base=one)
    yield plant('writes', 'no place where a write is allowed', 'outside the places it is allowed',
                lambda a: a['writes'].update(allowed=[]))
    yield plant('writes', 'a write call with a typing error', f'{PLANT}: this write call is found nowhere',
                lambda a: a['writes']['calls'].append(PLANT))
    yield plant('words', 'one argument name with two types', 'planted: another type',
                lambda a: a['commands'].extend(
                    [command(planted={'type': 'string'}), command(planted={'type': 'integer'})]))


def prove(app, out):
    lines, green = [], 0
    for check, fault, own, base, copies in plants(app):
        before = CHECKS[check](base)[0]
        red = next((finding for planted in copies for finding in CHECKS[check](planted)[0]
                    if own in finding and finding not in before), None)
        green += not red
        lines.append(f'{check}: {fault}: ' + (f'red: {red}' if red else 'STAYS GREEN: no new finding names this fault'))
    if not any(command['undo'] for command in app['commands']):
        green += 1
        lines.append('undo: STAYS GREEN: no command has undo: true, so no fault can be planted in one')
    show(out, lines + [f'result: {"FAIL" if green else "pass"}', 'not checked:',
                       '  The app itself: run this again without --prove.'])
    return int(bool(green))


def main(argv, out=sys.stdout, err=sys.stderr, *, show_skips=False):
    cli = [] if show_skips else None
    if '--cli' in argv:
        at = argv.index('--cli')
        argv, cli = argv[:at], argv[at + 1:]
        if not cli or '--prove' in argv:
            show(err, [__doc__.strip()])
            return 2
    paths = [a for a in argv if a != '--prove']
    if len(paths) != 1 or paths[0].startswith('-'):
        show(err, [__doc__.strip()])
        return 2
    try:
        app = read_input(paths[0])
    except Refused as error:
        show(err, [f'refused: {error}'])
        return 2
    if '--prove' in argv:
        if show_skips:
            show(out, ['help: not run (--prove checks planted faults only)'])
        return prove(app, out)
    return report(app, out, cli)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:], show_skips=True))

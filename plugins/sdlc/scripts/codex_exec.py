#!/usr/bin/env python3
"""Run a predefined SDLC role in Codex, emitting the runner's normalized result event."""
import argparse
from contextlib import contextmanager, ExitStack, nullcontext
import errno
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time

import codex_roles
import roots
import wtroot


@contextmanager
def open_directory(path):
    """Open an absolute canonical directory without following any path component."""
    if (not hasattr(os, 'O_DIRECTORY') or not hasattr(os, 'O_NOFOLLOW')
            or not all(f in os.supports_dir_fd for f in (os.open, os.mkdir, os.stat, os.unlink, os.rmdir))
            or os.listdir not in os.supports_fd):
        raise ValueError('SDLC_CODEX_ADD_DIR: no-follow directory-FD operations unavailable')
    if not path.startswith('/') or str(Path(path)) != path or '..' in Path(path).parts:
        raise ValueError('SDLC_CODEX_ADD_DIR: requires a canonical absolute directory')
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open('/', flags)
    try:
        for component in Path(path).parts[1:]:
            next_fd = os.open(component, flags, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        yield fd
    finally:
        os.close(fd)


def directory_identity(fd):
    info = os.fstat(fd)
    return [info.st_dev, info.st_ino]


def scope_refusal(token, reason):
    return ValueError('SDLC_CODEX_ADD_DIR: ' + reason + '; retained root ' + token['root']
                     + ' identity=' + str(token['root_id']) + ', prefix ' + token['prefix']
                     + ' identity=' + str(token['prefix_id']) + '; cleanup required')


@contextmanager
def scope_handles(token):
    """Reopen by no-follow traversal and bind every operation to the acquired objects."""
    try:
        with ExitStack() as stack:
            parent = stack.enter_context(open_directory(str(Path(token['root']).parent)))
            root = stack.enter_context(open_directory(token['root']))
            prefix = stack.enter_context(open_directory(token['prefix']))
            if (directory_identity(parent) != token['parent_id']
                    or directory_identity(root) != token['root_id']
                    or directory_identity(prefix) != token['prefix_id']):
                raise scope_refusal(token, 'directory identity changed')
            yield parent, root, prefix
    except OSError as exc:
        raise scope_refusal(token, 'directory identity changed or unavailable: ' + str(exc)) from exc


def acquire_scope(root, prefix, run_pid):
    if (str(Path(prefix).parent) != root or run_pid <= 0
            or Path(prefix).name != 'builder-' + str(run_pid)):
        raise ValueError('SDLC_CODEX_ADD_DIR: scoped directory is not the exact temporary prefix parent or run identifier')
    with open_directory(str(Path(root).parent)) as parent_fd, open_directory(root) as root_fd:
        token = dict(root=root, prefix=prefix, parent_id=directory_identity(parent_fd),
                     root_id=directory_identity(root_fd), prefix_id=None)
        # Atomic create-if-absent, relative to the opened root. A collision transfers no ownership.
        try:
            os.mkdir(Path(prefix).name, mode=0o700, dir_fd=root_fd)
        except OSError as exc:
            raise ValueError('SDLC_CODEX_ADD_DIR: cannot acquire owned temporary prefix: ' + prefix + ': ' + str(exc)) from exc
        try:
            fd = os.open(Path(prefix).name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root_fd)
        except OSError as exc:
            raise scope_refusal(token, 'cannot capture created-prefix identity: ' + str(exc)) from exc
        try:
            token['prefix_id'] = directory_identity(fd)
        finally:
            os.close(fd)
        with scope_handles(token):
            pass
        return token


def inspect_scope(token):
    """Read role-PID names through the verified root; leave all maintenance to the operator."""
    with scope_handles(token) as (_, root_fd, _):
        identifier = token['root']
        try:
            for name in os.listdir(root_fd):
                match = re.fullmatch(r'[a-z]+-([0-9]+)', name)
                if match is None:
                    continue
                identifier = str(Path(token['root']) / name)
                before = os.stat(name, dir_fd=root_fd, follow_symlinks=False)
                identity = [before.st_dev, before.st_ino]
                reason = None
                if not stat.S_ISDIR(before.st_mode):
                    reason = 'ambiguous non-directory entry'
                elif name == Path(token['prefix']).name:
                    if identity != token['prefix_id']:
                        reason = 'owned prefix identity changed'
                else:
                    try:
                        pid = int(match[1])
                        if pid <= 0:
                            raise ValueError('PID must be positive')
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        reason = 'proven dead owner'
                    except (OSError, ValueError, OverflowError) as exc:
                        reason = 'ambiguous owner: ' + str(exc)
                current = os.stat(name, dir_fd=root_fd, follow_symlinks=False)
                if (identity != [current.st_dev, current.st_ino]
                        or not stat.S_ISDIR(current.st_mode)):
                    reason = 'entry identity changed'
                if reason:
                    raise scope_refusal(token, reason + ': ' + identifier + ' identity=' + str(identity))
        except OSError as exc:
            raise scope_refusal(token, 'cannot inspect entry ' + identifier + ': ' + str(exc)) from exc
        finally:
            with scope_handles(token):
                pass


def registered_scoped_worktrees(token):
    # Read registrations, including missing/prunable paths. Never remove a worktree by path here.
    listing = subprocess.run(['git', 'worktree', 'list', '--porcelain', '-z'],
                             check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout
    prefix = token['prefix']
    return [os.fsdecode(field[9:]) for field in listing.split(b'\0') if field.startswith(b'worktree ')
            and any(p == prefix or p.startswith(prefix + '/')
                    for p in (os.fsdecode(field[9:]), os.path.realpath(os.fsdecode(field[9:]))))]


def cleanup_scope(token):
    with scope_handles(token) as (parent_fd, root_fd, prefix_fd):
        try:
            worktrees = registered_scoped_worktrees(token)
        except subprocess.CalledProcessError as exc:
            raise scope_refusal(token, 'cannot inspect Git worktree registrations') from exc
        if worktrees:
            raise scope_refusal(token, 'registered Git worktrees remain: ' + repr(worktrees))

        def clear(fd):
            for name in os.listdir(fd):
                with scope_handles(token):
                    pass
                before = os.stat(name, dir_fd=fd, follow_symlinks=False)
                if stat.S_ISDIR(before.st_mode):
                    child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                    try:
                        identity = directory_identity(child)
                        if identity != [before.st_dev, before.st_ino]:
                            raise scope_refusal(token, 'nested directory identity changed: ' + name)
                        clear(child)
                    finally:
                        os.close(child)
                    current = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    if identity != [current.st_dev, current.st_ino]:
                        raise scope_refusal(token, 'nested directory identity changed: ' + name)
                    os.rmdir(name, dir_fd=fd)
                else:
                    os.unlink(name, dir_fd=fd)

        clear(prefix_fd)
        with scope_handles(token):
            pass
        os.rmdir(Path(token['prefix']).name, dir_fd=root_fd)
        # The prefix is now gone. Recheck the root and its parent before removing an empty root.
        with open_directory(token['root']) as reopened, open_directory(str(Path(token['root']).parent)) as parent:
            if directory_identity(reopened) != token['root_id'] or directory_identity(parent) != token['parent_id']:
                raise scope_refusal(token, 'directory identity changed after prefix cleanup')
            try:
                os.rmdir(Path(token['root']).name, dir_fd=parent_fd)
            except OSError as exc:
                if exc.errno not in (errno.ENOTEMPTY, errno.EEXIST):
                    raise


def scoped_add_dir(value, role, sandbox, transport):
    """Consume an operator grant, never derive one from a handoff or project settings."""
    if value is None:
        return None
    refusal = 'SDLC_CODEX_ADD_DIR: '
    if role != 'builder' or sandbox != 'workspace-write' or transport != 'exec':
        raise ValueError(refusal + 'only a workspace-write Codex builder with exec transport is supported')
    cwd = Path.cwd()
    common_text = wtroot._git(cwd, 'rev-parse', '--path-format=absolute', '--git-common-dir')
    common = Path(common_text)
    if (not common_text or common.name != '.git' or not common.is_dir()
            or common.resolve(strict=True) != common
            or wtroot._git(cwd, 'rev-parse', '--is-inside-work-tree') != 'true'
            or wtroot._git(cwd, 'rev-parse', '--is-bare-repository') != 'false'):
        raise ValueError(refusal + 'requires an ordinary repository or its linked worktree')
    primary = common.parent
    if wtroot._git(primary, 'rev-parse', '--show-toplevel') != str(primary):
        raise ValueError(refusal + 'requires an ordinary primary checkout')
    current = Path(wtroot._git(cwd, 'rev-parse', '--show-toplevel'))
    default = wtroot.default_root(primary)
    for checkout in {primary, current}:
        configured = wtroot._config_root(checkout)
        if configured and Path(os.path.abspath(primary / configured)) != default:
            raise ValueError(refusal + 'custom worktree_root is unsupported')
    expected = default / 'tmp'
    if value != str(expected):
        raise ValueError(refusal + 'requires exactly one existing canonical absolute directory: ' + str(expected))
    try:
        with open_directory(value):
            pass
    except OSError as exc:
        raise ValueError(refusal + 'requires exactly one existing canonical absolute directory: ' + str(expected)) from exc
    for checkout in {primary, current}:
        if expected == checkout or expected in checkout.parents or checkout in expected.parents:
            raise ValueError(refusal + 'temporary root must be outside the primary and current checkout')
    return value


def launch_inputs(role, level, operator_add_dir):
    """Use identical definition and environment validation for preflight and launch."""
    root = codex_roles.ROOT
    definition = codex_roles.loads(root / 'adapters/codex/agents' / f'sdlc-{role}-{level.lower()}.toml')
    timeout = int(os.environ.get('SDLC_CODEX_TIMEOUT_SECONDS', '3600'))
    if timeout <= 0:
        raise ValueError('SDLC_CODEX_TIMEOUT_SECONDS must be positive')
    transport = os.environ.get('SDLC_CODEX_TRANSPORT', 'exec')
    if transport not in ('exec', 'subagent'):
        raise ValueError('unknown SDLC_CODEX_TRANSPORT: ' + transport)
    add_dir = scoped_add_dir(operator_add_dir, role, definition['sandbox_mode'], transport)
    return definition, timeout, transport, add_dir


def run(role, level, prompt, model=None, effort=None, request_file=None):
    ownership = os.environ.pop('SDLC_CODEX_SCOPE_TOKEN', None)
    definition, timeout, transport, add_dir = launch_inputs(role, level, os.environ.pop('SDLC_CODEX_ADD_DIR', None))
    token = json.loads(ownership) if ownership is not None else None
    if add_dir is not None and (token is None or token['root'] != add_dir
                                or token['prefix'] != os.environ.get('SDLC_TMP_WORKTREES')):
        raise ValueError('SDLC_CODEX_ADD_DIR: missing or mismatched internal ownership token')
    root = codex_roles.ROOT
    model = model or definition['model']
    effort = effort or definition['model_reasoning_effort']
    instructions = definition['developer_instructions'].replace(codex_roles.TOKEN, str(root))
    if transport == 'subagent':
        if not request_file and role in ('factory', 'solo'):
            import uuid
            exchange_dir = Path.cwd() / '.sdlc' / 'runtime'  # ignored runtime state, never a committed record
            roots.make(exchange_dir)
            if not (exchange_dir / '.gitignore').exists():
                (exchange_dir / '.gitignore').write_text('*\n', encoding='utf-8')
            request_file = str(exchange_dir / ('native-' + role + '-' + uuid.uuid4().hex + '.request.json'))
        if not request_file:raise ValueError('subagent transport requires --request-file')
        from codex_exchange import wait_for_agent
        return wait_for_agent(role, level, prompt, model, effort, request_file, timeout)
    env = dict(os.environ, SDLC_BACKEND='codex', SDLC_HEADLESS='1', SDLC_ROLE=role)
    if role == 'factory':
        # Setup happens in the launcher's context, before the factory enters its sandbox.
        codex_roles.install(Path.cwd())
        env['SDLC_CODEX_TRANSPORT'] = 'subagent'
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='sdlc-codex-') as tmp:
        final = Path(tmp) / 'final.md'
        command = ['codex', 'exec', '--ephemeral', '--json', '--color', 'never',
                   '--model', model, '-c', 'model_reasoning_effort=' + json.dumps(effort),
                   '-c', 'developer_instructions=' + json.dumps(instructions, ensure_ascii=False),
                   '-c', 'agents.enabled=' + ('true' if role == 'factory' else 'false'), '-c', 'approval_policy="never"',
                   '--sandbox', definition['sandbox_mode'], '--output-last-message', str(final), '-']
        if add_dir is not None:
            command[2:2] = ['--add-dir', add_dir]
        with scope_handles(token) if add_dir is not None else nullcontext():
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=None, text=True, env=env, start_new_session=True)
        def stop(*_):
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
        old_handlers = {s: signal.signal(s, stop) for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)}
        expired = threading.Event()
        def expire():
            expired.set()
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
        timer = threading.Timer(timeout, expire)
        timer.start()
        usage = None
        failed = False
        turns = 0
        try:
            process.stdin.write(prompt)
            process.stdin.close()
            for line in process.stdout:
                try:
                    event = json.loads(line)
                except ValueError:
                    event = {'text': line.rstrip()}
                # Retain raw Codex events without confusing the shared result selector.
                print(json.dumps({'type': 'codex_event', 'event': event}), flush=True)
                if event.get('type') in ('turn.failed', 'error'):
                    failed = True
                if event.get('type') == 'turn.completed':
                    turns += 1
                    usage = event.get('usage')
            rc = process.wait()
        finally:
            timer.cancel()
            if process.poll() is None:
                stop()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
            for sig, handler in old_handlers.items():
                signal.signal(sig, handler)
        text = final.read_text() if final.exists() else ''
        failed = failed or rc != 0 or expired.is_set() or not text.strip()
        print(json.dumps({'type': 'result', 'backend': 'codex', 'is_error': failed,
                          'result': text, 'total_cost_usd': None,
                          'duration_ms': round((time.monotonic() - started) * 1000),
                          'num_turns': turns, 'usage': usage}), flush=True)
        if expired.is_set():
            print('Codex role timed out', file=sys.stderr)
        return 1 if failed else 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('role'); p.add_argument('level'); p.add_argument('prompt')
    p.add_argument('--model'); p.add_argument('--effort'); p.add_argument('--request-file')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--preflight', action='store_true', help='validate launch inputs without launching Codex')
    mode.add_argument('--acquire-prefix', help='internal: acquire one prefix and emit its ownership token')
    mode.add_argument('--scope-check', help='internal: inspect role-PID entries through a verified root descriptor')
    mode.add_argument('--scope-cleanup', help='internal: clean only identity-bound owned directories')
    p.add_argument('--run-pid', type=int)
    args = p.parse_args()
    if args.scope_check is not None or args.scope_cleanup is not None:
        token = json.loads(args.scope_check if args.scope_check is not None else args.scope_cleanup)
        if args.scope_cleanup is not None:
            cleanup_scope(token)
        else:
            inspect_scope(token)
        return 0
    if args.acquire_prefix is not None:
        _, _, _, add_dir = launch_inputs(args.role, args.level, os.environ.pop('SDLC_CODEX_ADD_DIR', None))
        if add_dir is None or args.run_pid is None:
            raise ValueError('SDLC_CODEX_ADD_DIR: acquisition requires explicit scope and run PID')
        print(json.dumps(acquire_scope(add_dir, args.acquire_prefix, args.run_pid)))
        return 0
    if args.preflight:
        _, _, _, add_dir = launch_inputs(args.role, args.level, os.environ.pop('SDLC_CODEX_ADD_DIR', None))
        print(add_dir if add_dir is not None else '')
        return 0
    return run(args.role, args.level, args.prompt, args.model, args.effort, args.request_file)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as exc:
        print('Codex execution failed: ' + str(exc), file=sys.stderr)
        sys.exit(2)

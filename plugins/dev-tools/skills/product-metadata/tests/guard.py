"""Run a script of this skill in this process while a guard refuses everything that it must not do.

The guard is an audit hook of Python: it sees each socket, process and file, also those that a library opens.
"""
import contextlib
import io
import os
import sys
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / 'scripts'))
FORBIDDEN = ('socket.', 'subprocess.', 'urllib.', 'http.', 'shutil.', 'os.system', 'os.exec', 'os.fork', 'os.posix_spawn', 'os.spawn',
             'os.remove', 'os.rename', 'os.mkdir', 'os.rmdir', 'os.link', 'os.symlink', 'os.truncate', 'os.chmod', 'os.utime')
on = False
into = None  # the only folder that the script may make and write to, without a link or a .. in its path
opened = []


class Refused(BaseException):
    """Not an Exception, so that no `except` in a script can hide it."""


def inside(path):
    real = Path(path).resolve()
    return into in (real, *real.parents)


def hook(event, args):
    if not on:
        return
    if event.startswith(FORBIDDEN) and not (event == 'os.mkdir' and inside(args[0])):
        raise Refused(event)
    if event == 'open':
        path, mode, flags = args
        if set(mode or '') & set('wax+') or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
            if not inside(path):
                raise Refused('write')
        opened.append(str(path))


sys.addaudithook(hook)


@contextlib.contextmanager
def guarded(folder=None):
    global on, into
    opened.clear()
    on, into = True, folder and folder.resolve()
    try:
        yield
    finally:
        on = False


def run(script, *args, folder=None):
    """(exit status, output) of a script under the guard, which lets it write below `folder` only."""
    out = io.TextIOWrapper(io.BytesIO(), 'utf-8')
    with patch.object(sys, 'argv', [script.__file__, *map(str, args)]), contextlib.redirect_stdout(out), guarded(folder):
        status = script.main()
    out.flush()
    return status, out.buffer.getvalue().decode('utf-8')

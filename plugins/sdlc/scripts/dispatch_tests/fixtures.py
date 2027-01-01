import contextlib
import os
import tempfile
from pathlib import Path

SGPLAN = ('<!-- role=planner level=L1 model=sonnet effort=medium -->\n## Goal\nx\n\n## Step 1: Gates\nlevel: L1\n### Do\nx\n'
          '### Acceptance criteria\n- (guard) `bash plugins/sdlc/scripts/check.sh`\n\n## Assumptions\nNone\n\n## Risks\nNone\n')


@contextlib.contextmanager
def clean_env(**extra):
    saved = dict(os.environ)
    for k in [k for k in os.environ if k.startswith('SDLC_')]:
        del os.environ[k]
    os.environ['SDLC_GATE_DIR'] = str(Path(tempfile.gettempdir()) / 'gate')
    os.environ.update(extra)
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(saved)


@contextlib.contextmanager
def cwd(path):
    old = os.getcwd()
    os.chdir(str(path))
    try:
        yield
    finally:
        os.chdir(old)


@contextlib.contextmanager
def private_tmpdir(base):
    """Point the system temp dir (tempfile and $TMPDIR, for child processes too) at <base>/tmp, so the scratch root and
    its crash sweep see only this run's folders, never another run's under the real $TMPDIR/sdlc (T-0558)."""
    d = Path(base) / 'tmp'
    d.mkdir(parents=True, exist_ok=True)
    saved = tempfile.tempdir, os.environ.get('TMPDIR')
    tempfile.tempdir, os.environ['TMPDIR'] = str(d), str(d)
    try:
        yield d
    finally:
        tempfile.tempdir = saved[0]
        if saved[1] is None:
            os.environ.pop('TMPDIR', None)
        else:
            os.environ['TMPDIR'] = saved[1]

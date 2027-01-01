"""A Codex verifier judges the same pinned lane that finish checks (T-1474)."""
import json
import os
import subprocess

import order
from lanes_tests.fixtures import FIN_ENV, finish_state
from lanes_tests.ready import pin_fixture


def case_codex_pin(script, base):
    t, leaf, tree, branch, _ = pin_fixture(script, base, 'codex-pin')
    task = tree / '.sdlc' / '0001-fin'
    stub = t.dir / 'codex'
    stub.write_text("""#!/usr/bin/env python3
import pathlib, sys
pathlib.Path('fin2.txt').write_text('during review\\n')
pathlib.Path(__file__).with_name('prompt').write_text(sys.stdin.read())
out = sys.argv[sys.argv.index('--output-last-message') + 1]
pathlib.Path(out).write_text('## Verdict\\npass\\n\\n## Evidence\\nran\\n\\n## Loosened checks\\nNone\\n')
print('{"type":"turn.completed","usage":{"input_tokens":10,"output_tokens":5}}')
""")
    stub.chmod(0o755)
    env = dict(os.environ, PATH=str(t.dir) + os.pathsep + os.environ['PATH'],
               SDLC_BACKEND='codex', SDLC_CODEX_TRANSPORT='exec')
    run = subprocess.run(['bash', str(script.parent / 'run.sh'), 'verifier', 'L2', str(task / 'handoff.md')],
                         cwd=tree, env=env, capture_output=True, text=True)
    if run.returncode:
        return [f'Codex verifier failed: {run.stderr}']
    record = order.records_dir(task) / 'verifier-L2.dispatch.json'
    sha = json.loads(record.read_text()).get('review_sha') if record.exists() else None
    if not sha:
        t.write({'fin2.txt': 'more\n'}, cwd=tree)
        return [f'Codex pass missing its pin, unchanged lane: {t.lanes("finish", leaf, env=FIN_ENV)}']
    if t.g('show', f'{sha}:fin2.txt') != 'more' or f'Review sha: {sha}' not in (t.dir / 'prompt').read_text():
        return ['Codex did not receive the lane as it stood before launch']
    main = t.g('rev-parse', 'main')
    for label, reason in [('during review', 'changed since: fin2.txt'), ('old pass', 'names no commit it judged'),
                          ('after review', 'changed since: fin2.txt')]:
        if label == 'old pass':
            record.rename(t.dir / 'saved')
        if label == 'after review':
            (t.dir / 'saved').rename(record)
            t.write({'fin2.txt': 'late edit\n'}, cwd=tree)
        rc, out = t.lanes('finish', leaf, env=FIN_ENV)
        if rc != 1 or reason not in out or t.g('rev-parse', 'main') != main:
            return [f'Codex {label}: expected {reason}, got {rc}: {out}']
    t.write({'fin2.txt': 'more\n'}, cwd=tree)
    rc, out = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or finish_state(t, branch, leaf) != ('done', False, False, False) or t.g('show', 'main:fin2.txt') != 'more':
        return [f'Codex unchanged lane: {rc}: {out}']
    return []


def register_selftest(script, base, cases, need, each_mutant):
    @cases(15)
    def codex_pin():
        need('Codex pin', case_codex_pin(script, base), 'only the content sent to the verifier may land')

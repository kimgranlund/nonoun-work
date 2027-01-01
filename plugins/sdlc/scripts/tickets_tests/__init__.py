import pathlib
import re
import roots
import sys
import tempfile
import tickets
from tickets import (file_base, unfilled_line)
from .batch import batch_cases
from .private_notes import private_notes_cases
from . import (creation, closing, archive, worktrees, roots_layout, router, gates, migration, verdict, validation,
               inventory, installation)


def selftest():
    from functools import lru_cache
    from unittest.mock import patch

    misses = []
    cli_run = tickets.run

    def run(root, cmd, args=(), **kw):
        """The CLI run; a close with no reason defaults to --filer, the route these cases predate (T-0543). The
        verdict-gate cases pass filer=False."""
        if cmd == 'close' and kw.get('reason') is None:
            kw.setdefault('filer', True)
        keep = kw.pop('keep_template', False)
        if cmd == 'new':
            kw.setdefault('auto_root', False)  # these cases predate T-0814; its own cases call cli_run
        # Fixtures can initialize Git between commands. Within one command the repository
        # boundary stays fixed, so discover it once per root. Still read settings on every call.
        with patch.object(tickets, 'file_base', lru_cache(None)(file_base)), \
                patch.object(roots, 'agents_file', lru_cache(None)(roots.agents_file)):
            rc, out, err = cli_run(root, cmd, args, **kw)
        if cmd == 'new' and rc == 0 and not keep:  # a lane fills the handoff in before close (T-0529 gate)
            h = pathlib.Path(out)
            fill(h.parent.parent, h.parent.name)
        return rc, out, err

    def expect(label, cond):
        if not cond:
            misses.append(label)

    batch_cases(expect)
    private_notes_cases(expect)

    def fill(root, slug):
        """Fill in every template prompt line of a ticket's handoff, the way its lane would (the T-0529 gate). root is
        the dir holding the ticket folder (unfilled_line finds no _templates there and reads the plugin's)."""
        h = root / slug / 'handoff.md'
        text = h.read_text(encoding='utf-8')
        while (hole := unfilled_line(root, text)):
            lines = text.split('\n')
            lines[hole[0] - 1] = f'Filled in by the selftest, line {hole[0]}.'
            text = '\n'.join(lines)
        h.write_text(text, encoding='utf-8')

    def edit(root, slug, pattern, repl):
        h = root / slug / 'handoff.md'
        old = h.read_text(encoding='utf-8')
        new = re.sub(pattern, repl, old, count=1, flags=re.M)
        if new == old:
            raise AssertionError(f'selftest mutation did not apply: {slug} {pattern!r}')
        h.write_text(new, encoding='utf-8')

    with tempfile.TemporaryDirectory() as tmp:
        both, case, config, renamed_beta, snap, tree = creation.cases(edit, expect, fill, run, tmp)
        close_one, filer, fresh, notes, status, three, warned = closing.cases(both, case, config, edit, expect, run,
                                                                              snap, tree)
        archive.cases(both, case, close_one, config, edit, expect, filer, fill, fresh, notes, renamed_beta, run,
                      snap, status, three, tree, warned)
        worktrees.cases(close_one, expect, filer, fresh, run, snap, tmp)
        tr_filer, tr_root, tr_text = roots_layout.cases(edit, expect, run, snap, tmp, tree)
        router.cases(close_one, edit, expect, filer, fill, run, snap, tmp, tr_filer, tr_root, tr_text, tree)
        gates.cases(edit, expect, filer, run, snap, status, tmp)
        migration.cases(edit, expect, run, tmp)
    verdict.cases(close_one, edit, expect, filer, fresh, notes, run, snap, status)
    validation.cases(edit, expect, run)
    inventory.cases(edit, expect, run)
    installation.cases(cli_run, expect)

    if misses:
        print('tickets selftest: FAIL, these did not bite:', file=sys.stderr)
        for m in misses:
            print(f'  - {m}', file=sys.stderr)
        return 1
    print('tickets selftest: PASS')
    return 0

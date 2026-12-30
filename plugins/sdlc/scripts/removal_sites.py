"""Check the literal sites of file-based removal tests without running their cases (T-1495)."""

import ast
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TABLES = {('ticket_issues.py', 'MUTANTS'), ('ticket_issues.py', 'LABEL_MUTANTS'),
          ('gate_receipt.py', 'RULES'), ('settings_check.py', 'READERS')}
# These tables describe test inputs and exceptions, not edits to live scripts.
FIXTURES = {('loosened.py', 'CASES'), ('settings_check.py', 'NOT_A_READ')}
FILE = re.compile(r'[\w./-]+\.(?:py|sh|js|mjs)')


def literal(node):
    # Some sites are split so the quotation in the test does not match itself.
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return literal(node.left) + literal(node.right)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    raise ValueError(f'expected literal text on line {node.lineno}')


def candidate(row):
    """A filename followed by old and new text, or by a pair of texts."""
    if not isinstance(row, (ast.List, ast.Tuple)) or len(row.elts) < 3:
        return False
    for i, col in enumerate(row.elts[:-1]):
        if isinstance(col, ast.Constant) and isinstance(col.value, str) and FILE.fullmatch(col.value):
            after = row.elts[i + 1]
            if isinstance(after, (ast.Tuple, ast.List)) and len(after.elts) == 2:
                return True
            if i + 2 < len(row.elts) and all(isinstance(x, (ast.Constant, ast.BinOp)) for x in row.elts[i + 1:i + 3]):
                return True
    return False


def tables(root):
    for path in sorted(root.rglob('*.py')):
        src = path.read_text(encoding='utf-8')
        # Preselect modules with a filename in a top-level table. Parse the
        # complete source, including rows with comments or multiline strings.
        if not any(re.match(r'\w+\s*(?::[^=\n]+)?=\s*[(\[]', part)
                   and re.search(r"""['"][\w./-]+\.(?:py|sh|js|mjs)['"]\s*,""", part)
                   for part in re.split(r'(?m)(?=^[a-zA-Z_])', src)):
            continue
        for node in ast.parse(src, filename=path.name).body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)) or not isinstance(node.value, (ast.Tuple, ast.List)):
                continue
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if isinstance(target, ast.Name):
                key = (path.relative_to(root).as_posix(), target.id)
                if key in TABLES or (key not in FIXTURES and any(map(candidate, node.value.elts))):
                    yield key, node.value.elts


def site(table, row):
    if table == 'READERS':
        file, reader, case = row.elts
        if not isinstance(reader, ast.Tuple):
            return None  # Python readers are function names, not literal text substitutions.
        return case.id, literal(file), literal(reader.elts[0])
    label, *_, file, old, new = row.elts
    return literal(label), literal(file), literal(old)


def check(root, expected=TABLES):
    errors, counts, sources = [], {}, {}
    for key, rows in tables(root):
        filename, table = key
        if key not in expected:
            errors.append(f'{filename}: unknown removal table {table}')
            continue
        counts[key] = 0
        for i, row in enumerate(rows, 1):
            entry = site(table, row)
            if entry is None:
                continue
            label, name, text = entry
            if name not in sources:
                sources[name] = (root / name).read_text(encoding='utf-8')
            src = sources[name]
            if table == 'RULES':  # Same boundary as gate_receipt.py, whose table quotes its own sites.
                src = src.partition('\n# (label, case, file, marked line')[0]
            hits = src.count(text)
            if hits != 1:
                errors.append(f'{filename}:{table}[{i}] {label}: {name}: found {hits}, want 1')
            counts[key] += 1
    for filename, table in sorted(expected - counts.keys()):
        errors.append(f'{filename}: missing removal table {table}')
    return errors, counts, set(sources)


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        target = root / 'tickets.py'
        target.write_text('keep = True\n')
        table = root / 'ticket_issues.py'
        table.write_text("MUTANTS = [('example', 'tickets.py', 'keep = ' + 'True', 'pass')]\n")
        expected = {(table.name, 'MUTANTS')}
        assert check(root, expected)[0] == []
        for copies in (0, 2):
            target.write_text('keep = False\n' + 'keep = True\n' * copies)
            assert check(root, expected)[0] == [f'ticket_issues.py:MUTANTS[1] example: tickets.py: found {copies}, want 1']
        target.write_text('keep = True\n')
        (root / 'other.py').write_text(table.read_text().replace('MUTANTS', 'EXTRA'))
        assert check(root, expected)[0] == ['other.py: unknown removal table EXTRA']


if __name__ == '__main__':
    failures, totals, targets = check(HERE)
    for (script, name), count in totals.items():
        print(f'{script} {name}: {count} sites')
    if sys.argv[1:] == ['selftest']:
        from check_select import PREFIX, Selector
        selector = Selector()
        for path in targets | {f for f, _ in TABLES}:
            rel = PREFIX + (HERE / path).resolve().relative_to(HERE.parent).as_posix()
            assert 'removal-sites' in selector.select([rel]), rel
        assert selector.tiers['removal-sites'] == 'fast'
        selftest()
    for failure in failures:
        print(failure, file=sys.stderr)
    sys.exit(bool(failures))

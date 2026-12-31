"""Build small script fixtures from static imports of sibling .py files."""
import ast
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=128)
def _imports(source):
    """Cache by content because supervisor copies the same sources for every control."""
    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                names.add(node.module)
            elif node.level == 1:
                names.update(alias.name for alias in node.names)
    return {name + '.py' for name in names if name.isidentifier()}


def copy_modules(script, destination, *, omit=()):
    """Copy a script and its local imports, except filenames the fixture omits or stubs."""
    script, destination = Path(script), Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    seen = set(omit)
    pending = [script]
    while pending:
        path = pending.pop()
        if path.name in seen:
            continue
        seen.add(path.name)
        source = path.read_bytes()
        (destination / path.name).write_bytes(source)
        for name in _imports(source):
            sibling = path.with_name(name)
            if name not in seen and sibling.is_file():
                pending.append(sibling)

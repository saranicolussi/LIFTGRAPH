"""Thin helpers around the Relate Python package (pip install relate-db)."""
import re
from pathlib import Path

try:
    import relate
except ImportError:  # pragma: no cover
    relate = None


def connect(path, read_only=False):
    """Open a Relate store. path can be ':memory:', a directory or a single .rl file."""
    if relate is None:
        raise SystemExit("The Relate Python package is missing. Install it with:  pip install relate-db")
    target = str(path)
    if read_only:
        try:
            return relate.connect(target, read_only=True)
        except TypeError:
            pass  # older bindings without the keyword: queries in this project never write anyway
    return relate.connect(target)


def rows(db, query, params=None):
    """Run one Cypher statement and return the result as a list of dicts."""
    res = db.execute(query, params or {})
    if res is None:
        return []
    if hasattr(res, "data"):
        return list(res.data())
    return [dict(r) for r in res]


def close(db):
    """Commit (if the binding is transactional) and close the store."""
    if hasattr(db, "commit"):
        try:
            db.commit()
        except Exception:
            pass
    if hasattr(db, "close"):
        db.close()


def statements(text):
    """Split a .cypher file into statements: drops // comment lines, splits on ';' at line end."""
    body = "\n".join(l for l in text.splitlines() if not l.strip().startswith("//"))
    return [s.strip() for s in re.split(r";\s*(?:\n|$)", body) if s.strip()]


def read_cypher(path):
    return statements(Path(path).read_text(encoding="utf-8"))

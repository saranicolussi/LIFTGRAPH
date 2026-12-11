"""The query catalog: every graph/queries/*.cypher file is a named, parameterised, documented query.

The header of each file (// name, // description, // params) is what the CLI and the agent show,
so the catalog doubles as a small semantic layer: business questions -> Cypher on the graph.
"""
import re
from . import QUERY_DIR
from .db import rows, statements


class Query:
    def __init__(self, path):
        text = path.read_text(encoding="utf-8")
        head = dict(re.findall(r"^//\s*(name|description|params):\s*(.*)$", text, re.M))
        self.name = head.get("name", path.stem)
        self.description = head.get("description", "")
        self.params_doc = head.get("params", "none")
        self.param_names = sorted(set(re.findall(r"\$(\w+)", text)))
        self.cypher = statements(text)[0]
        self.path = path

    def run(self, db, **params):
        missing = [p for p in self.param_names if p not in params]
        if missing:
            raise ValueError(f"{self.name}: missing parameter(s) {missing}. Expected: {self.params_doc}")
        cypher = self.cypher
        if "limit" in params:                       # inline LIMIT for maximum dialect compatibility
            cypher = cypher.replace("$limit", str(int(params.pop("limit"))))
        result = rows(db, cypher, {k: v for k, v in params.items() if k in self.param_names})
        if self.name == "unit_status_now":          # UNION result: order in Python
            result.sort(key=lambda r: (str(r.get("at")), r.get("source")))
        return result


def catalog():
    return {q.name: q for q in (Query(p) for p in sorted(QUERY_DIR.glob("*.cypher")))}


def table(result, max_width=60):
    """Plain-text table for terminal output."""
    if not result:
        return "  (no rows)"
    cols = list(result[0].keys())
    cell = lambda v: ("" if v is None else str(v))[:max_width]
    w = {c: max(len(c), *(len(cell(r.get(c))) for r in result)) for c in cols}
    line = "  " + "  ".join(c.ljust(w[c]) for c in cols)
    sep = "  " + "  ".join("-" * w[c] for c in cols)
    body = ["  " + "  ".join(cell(r.get(c)).ljust(w[c]) for c in cols) for r in result]
    return "\n".join([line, sep] + body)

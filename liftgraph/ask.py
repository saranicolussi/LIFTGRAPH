"""
Ask the LiftGraph store a business question.

    python -m liftgraph.ask list                                      # the query catalog
    python -m liftgraph.ask demo                                      # the guided demo (story S1 + extras)
    python -m liftgraph.ask kbq01_how_fixed_on_comparable_units equipmentId=ELVU0630GLBS77703 faultCode=2104-7
    python -m liftgraph.ask cypher "MATCH (r:Rule) RETURN r.ruleId, r.name"   # any read-only Cypher
"""
import argparse, sys
from . import DEFAULT_STORE
from .db import connect, rows, close
from .queries import catalog, table

S1 = dict(equipmentId="ELVU0630GLBS77703", faultCode="2104-7")
DEMO = [
    ("Which elevators need attention now? (open cases, no ticket yet)", "fleet_open_cases", dict(since="2026-11-01", limit=8)),
    ("What is happening on elevator ELVU0630GLBS77703? Remote monitoring + service tool, November 2026",
     "unit_status_now", dict(equipmentId=S1["equipmentId"], since="2026-11-01")),
    ("KBQ-01 · How was fault 2104-7 fixed on comparable elevators, and what holds?", "kbq01_how_fixed_on_comparable_units", S1),
    ("KBQ-02 · Which repairs should NOT be tried?", "kbq02_repairs_not_to_try", S1),
    ("KBQ-03 · How strong is the evidence?", "kbq03_strength_of_evidence", S1),
    ("Recommendation · cheapest fix that works (>= 5 cases, >= 70% success)", "recommend_repair", S1),
    ("Guided procedure for 2104-7", "guided_procedure", dict(faultCode="2104-7")),
    ("Proprietary code 6231 read on a C60 elevator: what does it mean?", "resolve_raw_code", dict(unitId="ULAP82753", rawCode="6231")),
    ("Weak evidence case: traction motor overheating 4105-0 on ELVU0800GLAN85796", "kbq03_strength_of_evidence",
     dict(equipmentId="ELVU0800GLAN85796", faultCode="4105-0")),
    ("Parts most often replaced for nothing (no fault found)", "nff_parts", dict(limit=6)),
    ("Early-warning codes before a brake failure 3305-7", "co_occurring_faults", dict(faultCode="3305-7", limit=3)),
]

WRITE = ("CREATE", "MERGE", "SET ", "DELETE", "REMOVE", "DROP", "LOAD CSV", "DETACH")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--store", default=str(DEFAULT_STORE))
    ap.add_argument("command", help="list | demo | cypher | <query name>")
    ap.add_argument("args", nargs="*", help="key=value parameters, or the Cypher text for 'cypher'")
    a = ap.parse_args(argv)
    cat = catalog()
    if a.command == "list":
        for q in cat.values():
            print(f"{q.name}\n    {q.description}\n    params: {q.params_doc}\n")
        return
    db = connect(a.store, read_only=True)
    try:
        if a.command == "demo":
            for i, (title, name, params) in enumerate(DEMO, 1):
                print(f"\n{i}. {title}\n   [{name}]")
                print(table(cat[name].run(db, **params)))
        elif a.command == "cypher":
            text = " ".join(a.args)
            if any(w in text.upper() for w in WRITE):
                sys.exit("Only read-only Cypher is allowed here.")
            print(table(rows(db, text)))
        elif a.command in cat:
            params = dict(kv.split("=", 1) for kv in a.args)
            if "limit" in params:
                params["limit"] = int(params["limit"])
            print(table(cat[a.command].run(db, **params)))
        else:
            sys.exit(f"Unknown command {a.command!r}. Try: list")
    finally:
        close(db)


if __name__ == "__main__":
    main()

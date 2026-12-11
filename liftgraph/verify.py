"""
Verify the graph: run the KBQ queries on the Relate store and compare every number with an
independent plain-Python computation on the CSV files (liftgraph/reference.py).

    python -m liftgraph.verify
Exit code 0 when everything matches.
"""
import argparse, sys
from . import DEFAULT_STORE
from .db import connect, rows, close
from .queries import catalog
from .reference import Reference

PROTAGONISTS = {  # story: (equipment id, fault code)
    "S1 door close timeout": ("ELVU0630GLBS77703", "2104-7"),
    "S2 brake not releasing": ("ELVC0450TLBS81831", "3305-7"),
    "S3 inverter overheating (proprietary codes)": ("ELVU1600GLAP82753", "4201-0"),
    "S4 motor overheating (weak evidence)": ("ELVU0800GLAN85796", "4105-0"),
    "S5 levelling error (Stratlift)": ("STRF0630GLAS77522", "1520-2"),
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--store", default=str(DEFAULT_STORE))
    a = ap.parse_args(argv)
    ref, cat = Reference(), catalog()
    db = connect(a.store, read_only=True)
    fails = 0

    def check(label, got, exp):
        nonlocal fails
        ok = got == exp
        fails += not ok
        print(f"  [{'OK' if ok else 'KO'}] {label}" + ("" if ok else f"\n        graph:     {got}\n        reference: {exp}"))

    try:
        print("Inferred labels over the whole graph")
        c = ref.counts()
        g = rows(db, "MATCH (t:ServiceTicket) RETURN count(t) AS tickets, "
                     "count(CASE WHEN t:IneffectiveRepair THEN 1 END) AS ineffective, "
                     "count(CASE WHEN t:UnnecessaryReplacement THEN 1 END) AS unnecessary, "
                     "count(CASE WHEN t:MonitoringConfirmedTicket THEN 1 END) AS confirmed")[0]
        for k in ("tickets", "ineffective", "unnecessary", "confirmed"):
            check(f"{k}: {c[k]}", g[k], c[k])
        for story, (eq, fc) in PROTAGONISTS.items():
            print(f"\n{story}  ·  {eq}  ·  {fc}")
            k1 = {r["solution"]: (r["repairs"], r["ineffective"], r["successPct"], r["partNoFaultFound"])
                  for r in cat["kbq01_how_fixed_on_comparable_units"].run(db, equipmentId=eq, faultCode=fc)}
            e1 = {r["solution"]: (r["repairs"], r["ineffective"], r["success_pct"], r["no_fault_found"]) for r in ref.kbq01(eq, fc)}
            check("KBQ-01 repairs / ineffective / success % / NFF per solution", k1, e1)
            k2 = sorted(r["solution"] for r in cat["kbq02_repairs_not_to_try"].run(db, equipmentId=eq, faultCode=fc))
            check(f"KBQ-02 not to try: {k2}", k2, sorted(r["solution"] for r in ref.kbq02(eq, fc)))
            k3 = cat["kbq03_strength_of_evidence"].run(db, equipmentId=eq, faultCode=fc)[0]
            e3 = ref.kbq03(eq, fc)
            check(f"KBQ-03 evidence: {e3['repairs']} tickets, {e3['units']} units, {e3['confirmed_by_monitoring']} confirmed",
                  (k3["repairs"], k3["units"], k3["confirmedByMonitoring"], k3["partsAnalysed"], k3["partNoFaultFound"]),
                  (e3["repairs"], e3["units"], e3["confirmed_by_monitoring"], e3["parts_analysed"], e3["no_fault_found"]))
    finally:
        close(db)
    print("\nALL CHECKS PASSED" if not fails else f"\n{fails} CHECK(S) FAILED")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()

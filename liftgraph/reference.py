"""
Reference answers computed straight from the CSV files with plain Python (no graph).

This is an independent implementation of the same business definitions the graph rules encode.
`verify.py` runs the Cypher queries on the Relate store and compares them with these numbers, so
anyone can check that the graph answers are right.
"""
import csv, math
from collections import defaultdict
from datetime import date, timedelta
from . import CSV_DIR


def half_up(x):
    """Cypher round(): halves go up (Python round() would go to even)."""
    return int(math.floor(x + 0.5))


def load(name, csv_dir=CSV_DIR):
    with open(csv_dir / f"{name}.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class Reference:
    def __init__(self, csv_dir=CSV_DIR):
        L = lambda n: load(n, csv_dir)
        self.catalog = {r["config_code"]: r for r in L("01_prd_product_catalog")}
        self.units = {r["unit_code"]: r for r in L("02_prd_unit_registry")}
        self.unit_by_eq = {r["equipment_id"]: r for r in self.units.values()}
        oem = {(r["controller_platform"], r["oem_error_code"]): r["fault_code"] for r in L("06_ref_oem_code_crossref")}
        self.solutions = {r["solution_code"]: r for r in L("09_ref_repair_solution_catalog")}
        ai = {r["ticket_number"]: r for r in L("12_ai_ticket_text_extraction")}
        returns = L("13_qlt_part_return_analysis")
        self.positions = L("11_fsm_ticket_position")
        self.parts = {r["part_number"]: r for r in L("08_prt_part_master")}
        self.monitoring = L("05_mon_fault_days")
        mon_by = defaultdict(list)
        for r in self.monitoring:
            mon_by[(r["equipment_id"], r["fault_code"])].append(r["event_date"])
        self.tickets = []
        for h in L("10_fsm_ticket_header"):
            a = ai[h["ticket_number"]]
            pf = self.catalog[h["config_code"]]["controller_platform"]
            fault = a["fault_code"] or (oem.get((pf, a["oem_error_code"]), "") if a["oem_error_code"] else "")
            t = dict(h, fault=fault, solution=a["repair_solution_code"], platform=pf,
                     equipment_id=self.units[h["unit_code"]]["equipment_id"])
            days = mon_by.get((t["equipment_id"], fault), []) if fault else []
            check_from = (date.fromisoformat(h["failure_date"]) - timedelta(days=30)).isoformat()
            t["recurrence"] = any(h["repair_date"] < d <= h["follow_up_end_date"] for d in days)
            t["confirmed"] = any(check_from <= d <= h["failure_date"] for d in days)
            self.tickets.append(t)
        by_uf = defaultdict(list)
        for t in self.tickets:
            if t["fault"]:
                by_uf[(t["unit_code"], t["fault"])].append(t)
        for t in self.tickets:
            t["repeat"] = any(o is not t and t["repair_date"] < o["failure_date"] <= t["follow_up_end_date"]
                              for o in by_uf.get((t["unit_code"], t["fault"]), []))
            t["ineffective"] = t["recurrence"] or t["repeat"]
        nff = {r["ticket_number"] for r in returns if r["verdict"] == "NO_FAULT_FOUND"}
        returned = {r["ticket_number"] for r in returns}
        for t in self.tickets:
            t["nff"] = t["ticket_number"] in nff
            t["returned"] = t["ticket_number"] in returned
        self.returns = returns

    # --- helpers --------------------------------------------------------------------------------
    def comparable_tickets(self, equipment_id, fault):
        u = self.unit_by_eq[equipment_id]
        return [t for t in self.tickets if t["fault"] == fault and t["config_code"] == u["config_code"]
                and t["unit_code"] != u["unit_code"]]

    # --- KBQ-01 ---------------------------------------------------------------------------------
    def kbq01(self, equipment_id, fault):
        g = defaultdict(list)
        for t in self.comparable_tickets(equipment_id, fault):
            g[t["solution"]].append(t)
        out = []
        for s, ts in g.items():
            bad = sum(t["ineffective"] for t in ts)
            out.append(dict(solution=s, repairs=len(ts), ineffective=bad, effective=len(ts) - bad,
                            success_pct=half_up(100 * (len(ts) - bad) / len(ts)),
                            cost_eur=int(self.solutions[s]["indicative_cost_eur"]),
                            no_fault_found=sum(t["nff"] for t in ts)))
        return sorted(out, key=lambda r: (-r["success_pct"], r["cost_eur"]))

    # --- KBQ-02 ---------------------------------------------------------------------------------
    def kbq02(self, equipment_id, fault):
        return [r for r in self.kbq01(equipment_id, fault) if r["ineffective"] * 2 > r["repairs"]]

    # --- KBQ-03 ---------------------------------------------------------------------------------
    def kbq03(self, equipment_id, fault):
        ts = self.comparable_tickets(equipment_id, fault)
        return dict(repairs=len(ts), units=len({t["unit_code"] for t in ts}),
                    confirmed_by_monitoring=sum(t["confirmed"] for t in ts),
                    parts_analysed=sum(t["returned"] for t in ts), no_fault_found=sum(t["nff"] for t in ts),
                    first_case=min((t["failure_date"] for t in ts), default=None),
                    last_case=max((t["failure_date"] for t in ts), default=None))

    def counts(self):
        return dict(tickets=len(self.tickets), units=len(self.units),
                    ineffective=sum(t["ineffective"] for t in self.tickets),
                    unnecessary=sum(t["nff"] for t in self.tickets),
                    confirmed=sum(t["confirmed"] for t in self.tickets))


if __name__ == "__main__":
    import json
    ref = Reference()
    print(json.dumps(ref.counts()))

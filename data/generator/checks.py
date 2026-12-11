#!/usr/bin/env python3
"""
Consistency checks on the generated CSV files. Works ONLY on the files, like the graph will.
Usage: python3 data/generator/checks.py
"""
import json, os, re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from liftgraph import CSV_DIR
from liftgraph.reference import Reference, load

problems = []


def check(label, ok, detail=""):
    print(f"[{'OK' if ok else 'KO'}] {label} {detail}")
    if not ok:
        problems.append(label)


L = load
cat, units, comp, fd, fmt, mon, oem, svc = (L(n) for n in ["01_prd_product_catalog", "02_prd_unit_registry", "03_ref_component_tree",
    "04_ref_fault_code_dictionary", "04b_ref_fault_code_service_tool_format", "05_mon_fault_days", "06_ref_oem_code_crossref",
    "07_svc_tool_fault_readings"])
part, refurb, sol, hdr, win, pos, ai, ret, gp = (L(n) for n in ["08_prt_part_master", "08b_prt_refurbished_part_numbers",
    "09_ref_repair_solution_catalog", "10_fsm_ticket_header", "10b_fsm_ticket_monitoring_window", "11_fsm_ticket_position",
    "12_ai_ticket_text_extraction", "13_qlt_part_return_analysis", "14_svc_guided_procedure_steps"])
S = lambda rows, k: {r[k] for r in rows}
cfgs, faults, parts = S(cat, "config_code"), S(fd, "fault_code"), S(part, "part_number")
ucode = {u["unit_code"]: u for u in units}
eq = S(units, "equipment_id"); tags = S(units, "unit_tag")
plat = {c["config_code"]: c["controller_platform"] for c in cat}
oem_key = {(o["controller_platform"], o["oem_error_code"]) for o in oem}
tag_pf = {u["unit_tag"]: plat[u["config_code"]] for u in units}

print("== Link integrity ==")
check("unit config -> catalogue", all(u["config_code"] in cfgs for u in units))
check("equipment_id / unit_tag / unit_code unique", len(eq) == len(tags) == len(ucode) == len(units))
check("unit_tag = equipment_id[4] + equipment_id[10..17]", all(u["equipment_id"][3] + u["equipment_id"][9:] == u["unit_tag"] for u in units))
check("monitoring: equipment_id -> unit", all(r["equipment_id"] in eq for r in mon))
check("monitoring: fault code -> dictionary", all(r["fault_code"] in faults for r in mon))
check("service tool: unit_tag -> unit", all(r["unit_tag_entered"] in tags for r in svc))
check("service tool: raw code resolvable (LMS format or OEM per platform)",
      all(r["fault_code_raw"] in S(fmt, "service_tool_code") or (tag_pf[r["unit_tag_entered"]], r["fault_code_raw"]) in oem_key for r in svc))
check("ticket: unit_code -> unit", all(h["unit_code"] in ucode for h in hdr))
check("ticket: unit_tag = tag of same unit", all(ucode[h["unit_code"]]["unit_tag"] == h["unit_tag"] for h in hdr))
tickets = S(hdr, "ticket_number")
check("positions / window / AI / returns -> ticket", all(r["ticket_number"] in tickets for r in pos + win + ai + ret) and len(ai) == len(hdr))
known = parts | S(refurb, "refurbished_part_number")
check("every line / returned part number is known (base or refurbished)",
      all(p["part_number"] in known for p in pos if p["position_type"] == "PART") and all(r["part_number"] in known for r in ret))
check("causal part -> part master", all(p["causal_part_number"] in parts for p in pos))
check("labour operation -> solution catalogue", all(p["operation_code"] in S(sol, "operation_code") for p in pos if p["position_type"] == "LABOUR"))
check("failure_code: 14 chars, chars 4-10 = component", all(len(p["failure_code"]) == 14 and p["failure_code"][3:10] == p["component_defect_code"] for p in pos))
check("AI: solution -> catalogue", all(a["repair_solution_code"] in S(sol, "solution_code") for a in ai))
check("AI: fault_code -> dictionary", all(a["fault_code"] in faults for a in ai if a["fault_code"]))
cfg_of = {h["ticket_number"]: h["config_code"] for h in hdr}
oem_ai = [a for a in ai if a["oem_error_code"]]
check("AI: oem_error_code -> crossref per platform", all((plat[cfg_of[a["ticket_number"]]], a["oem_error_code"]) in oem_key for a in oem_ai),
      f"({len(oem_ai)} tickets with OEM code only)")
codes = S(comp, "component_code")
check("component parent exists", all(c["parent_component_code"] in codes for c in comp if c["parent_component_code"]))
check("dictionary component -> tree", all(f["component_code"] in codes for f in fd))
check("procedures: fault -> dictionary", all(g["fault_code"] in faults for g in gp))
tot = Counter()
for p in pos:
    tot[p["ticket_number"]] += float(p["amount_eur"])
check("ticket total = sum of positions", all(abs(float(h["total_amount_eur"]) - tot[h["ticket_number"]]) < 0.02 for h in hdr))

print("\n== Chronology ==")
check("monitoring first_seen <= last_seen, same day", all(r["first_seen"] <= r["last_seen"] and r["first_seen"][:10] == r["event_date"] == r["last_seen"][:10] for r in mon))
check("installation < failure <= repair <= ticket <= approval",
      all(ucode[h["unit_code"]]["installation_date"] < h["failure_date"] <= h["repair_date"] <= h["ticket_date"] <= h["approval_date"] for h in hdr))
check("data within cutoff 2026-11-30", max(r["event_date"] for r in mon) <= "2026-11-30" and max(h["approval_date"] for h in hdr) <= "2026-11-30")

print("\n== Forbidden strings (real elevator brands) ==")
FORBID = [r"\botis\b", r"\bkone\b", r"schindler", r"thyssen", r"\btke\b", r"mitsubishi", r"fujitec", r"hitachi", r"orona"]
hits = {}
for fn in sorted(os.listdir(CSV_DIR)):
    txt = open(CSV_DIR / fn, encoding="utf-8").read()
    for pat in FORBID:
        n = len(re.findall(pat, txt, re.I))
        if n:
            hits[(fn, pat)] = n
check("no forbidden string in CSV files", not hits, str(hits) if hits else "")

print("\n== Derived outcome vs generator truth ==")
ref = Reference()
facts = json.load(open(Path(__file__).with_name("_facts.json")))
truth, conn = facts["truth"], facts["connected"]
mism = [t for t in ref.tickets if t["ticket_number"] in truth and truth[t["ticket_number"]] == t["ineffective"]]
check("derived outcome = real outcome (exceptions only on units without remote monitoring)",
      all(not conn[t["unit_code"]] for t in mism), f"({len(mism)} unobservable failures out of {len(truth)} story tickets)")
STORY_FAULT = {"S1": "2104-7", "S2": "3305-7", "S3": "4201-0", "S4": "4105-0", "S5": "1520-2"}
for sid, p in facts["protagonists"].items():
    n = sum(1 for t in ref.tickets if t["unit_code"] == p["unit_code"] and t["fault"] == STORY_FAULT[sid])
    check(f"protagonist {sid} has no ticket yet on its story fault", n == 0)
print("\nPROBLEMS:", problems if problems else "none")
sys.exit(1 if problems else 0)

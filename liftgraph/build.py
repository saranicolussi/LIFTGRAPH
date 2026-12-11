"""
Build the LiftGraph store: load the 17 CSV files into Relate, then apply the 16 rule statements.

    python -m liftgraph.build                 # writes store/liftgraph.rl
    python -m liftgraph.build --store ./g     # any other path (directory or .rl file)

The build is deterministic: it deletes the old store and rebuilds it from the CSV files.
"""
import argparse, csv, shutil, time
from pathlib import Path
from . import CSV_DIR, RULE_DIR, ROOT, DEFAULT_STORE
from .db import connect, rows, close, read_cypher

LOAD_DIR = ROOT / "graph" / "load"
BATCH = 2000


def camel(s):
    head, *tail = s.split("_")
    return head + "".join(t[:1].upper() + t[1:] for t in tail)


def typed(v):
    """CSV text -> int / float / bool / str; empty -> None (the property is not set)."""
    if v == "":
        return None
    if v in ("true", "false"):
        return v == "true"
    if v.isdigit() and len(v) < 10 and (v == "0" or not v.startswith("0")):
        return int(v)
    try:
        if "." in v and v.replace(".", "", 1).replace("-", "", 1).isdigit():
            return float(v)
    except ValueError:
        pass
    return v


def csv_rows(name):
    with open(CSV_DIR / f"{name}.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def props(r, keep=None, rename=None, drop=()):
    """Turn a CSV row into a property map: camelCase keys, typed values, no nulls."""
    rename = rename or {}
    out = {}
    for k, v in r.items():
        if k in drop or (keep is not None and k not in keep):
            continue
        t = typed(v)
        if t is not None:
            out[rename.get(k, camel(k))] = t
    return out


# Codes that must stay strings even when they look numeric
KEEP_STR = {"unit_code", "config_code", "component_code", "part_number", "main_part_number", "causal_part_number",
            "ticket_number", "oem_error_code", "installing_branch_code", "service_branch_code", "branch_code",
            "fault_code_raw", "parent_component_code", "part_family_code", "module_sw_version", "firmware_version",
            "operation_code", "component_defect_code", "failure_code", "controller_platform", "supplier_code_hex"}


def clean(r):
    """Typed copy of a row, keeping identifier columns as strings."""
    return {k: (v if k in KEEP_STR else typed(v)) if v != "" else None for k, v in r.items()}


def str_props(r, **kw):
    p = props(r, **kw)
    rename = kw.get("rename") or {}
    for k in KEEP_STR:
        if k in r and r[k] != "" and (kw.get("keep") is None or k in kw["keep"]) and k not in kw.get("drop", ()):
            p[rename.get(k, camel(k))] = r[k]
    return p


def prepare():
    """Map every CSV file to the parameter rows expected by graph/load/*.cypher."""
    P = {}
    P["01_product_catalog"] = [dict(clean(r), props=str_props(r, keep={"config_description", "model_code", "model_name",
                               "rated_load_kg", "rated_speed_mps", "drive_type", "door_type"}))
                               for r in csv_rows("01_prd_product_catalog")]
    P["02_unit_registry"] = [dict(clean(r), props=str_props(r, drop={"unit_code", "config_code"}))
                             for r in csv_rows("02_prd_unit_registry")]
    P["03_component_tree"] = [clean(r) for r in csv_rows("03_ref_component_tree")]
    tool = {r["fault_code"]: r["service_tool_code"] for r in csv_rows("04b_ref_fault_code_service_tool_format")}
    P["04_fault_codes"] = [dict(clean(r), props=dict(str_props(r, drop={"fault_code", "component_code"}), serviceToolCode=tool[r["fault_code"]]))
                           for r in csv_rows("04_ref_fault_code_dictionary")]
    P["05_monitoring_events"] = [dict(fault_code=r["fault_code"],
                                      props=str_props(r, drop={"fault_code"}, rename={"equipment_id": "reportedEquipmentId",
                                                                                        "fault_code": "reportedFaultCode"}))
                                 for r in csv_rows("05_mon_fault_days")]
    P["06_oem_codes"] = [dict(controller_platform=r["controller_platform"], fault_code=r["fault_code"],
                              props=str_props(r, drop={"fault_code"}, rename={"controller_platform": "platformCode"}))
                         for r in csv_rows("06_ref_oem_code_crossref")]
    sess_cols = {"session_file_name", "tool_serial", "branch_code", "unit_tag_entered", "session_timestamp", "trip_count"}
    P["07_service_tool"] = [dict(session_id=r["session_id"],
                                 session=str_props(r, keep=sess_cols, rename={"unit_tag_entered": "enteredUnitTag", "session_file_name": "fileName"}),
                                 props=dict(str_props(r, keep={"controller_module", "module_sw_version", "fault_code_raw", "fault_status",
                                                               "occurrences", "fault_description"},
                                                      rename={"fault_code_raw": "rawFaultCode", "fault_description": "readingDescription"}),
                                            readingId=f"{r['session_id']}|{r['fault_code_raw']}"))
                            for r in csv_rows("07_svc_tool_fault_readings")]
    refurb = {r["part_number"]: r["refurbished_part_number"] for r in csv_rows("08b_prt_refurbished_part_numbers")}
    P["08_parts"] = []
    for r in csv_rows("08_prt_part_master"):
        p = str_props(r, drop={"part_number", "component_code"})
        if r["part_number"] in refurb:
            p["refurbishedPartNumber"] = refurb[r["part_number"]]
        P["08_parts"].append(dict(clean(r), props=p))
    P["09_solutions"] = [dict(clean(r), props=str_props(r, drop={"solution_code", "component_code", "main_part_number"}))
                         for r in csv_rows("09_ref_repair_solution_catalog")]
    window = {r["ticket_number"]: r["monitoring_check_from_date"] for r in csv_rows("10b_fsm_ticket_monitoring_window")}
    ai = {r["ticket_number"]: r for r in csv_rows("12_ai_ticket_text_extraction")}
    P["10_tickets"] = []
    for r in csv_rows("10_fsm_ticket_header"):
        a = ai[r["ticket_number"]]
        p = str_props(r, drop={"unit_code", "config_code"}, rename={"unit_tag": "recordedUnitTag"})
        p["monitoringCheckFromDate"] = window[r["ticket_number"]]
        p.update(str_props(a, keep={"symptom", "failure_mode", "failure_mode_category", "extraction_confidence", "oem_error_code"},
                           rename={"oem_error_code": "citedOemErrorCode"}))
        P["10_tickets"].append(dict(ticket_number=r["ticket_number"], unit_code=r["unit_code"], config_code=r["config_code"],
                                    solution_code=a["repair_solution_code"], fault_code=a["fault_code"] or None, props=p))
    P["11_ticket_lines"] = [dict(clean(r), props=dict(str_props(r, keep={"position_number", "position_type", "operation_code", "quantity",
                                                                         "labour_hours", "amount_eur", "part_number"},
                                                                rename={"part_number": "recordedPartNumber", "position_type": "lineType"}),
                                                     lineId=f"{r['ticket_number']}|{r['position_number']}"))
                            for r in csv_rows("11_fsm_ticket_position")]
    P["13_part_returns"] = [dict(ticket_number=r["ticket_number"],
                                 props=str_props(r, drop={"ticket_number"}, rename={"part_number": "recordedPartNumber"}))
                            for r in csv_rows("13_qlt_part_return_analysis")]
    P["14_procedures"] = [dict(clean(r), props=dict(str_props(r, keep={"step_number", "instruction", "special_tool", "estimated_minutes"}),
                                                    stepId=f"{r['procedure_id']}|{r['step_number']}"))
                          for r in csv_rows("14_svc_guided_procedure_steps")]
    # part numbers in the catalogue must stay strings even if numeric
    for r in P["08_parts"]:
        r["part_number"] = str(r["part_number"])
    return P


RULES_META = [
    ("R01", "Monitoring event observed on unit", "equipment id in remote monitoring = equipment id of the unit"),
    ("R02", "Service session performed on unit", "unit tag typed in the service tool = unit tag of the unit"),
    ("R04", "Unit controller platform", "unit -> configuration -> controller platform"),
    ("R05", "Comparable units", "two different units with the same configuration"),
    ("R06", "Service reading to fault code (standard format)", "raw code = service-tool format of a fault code"),
    ("R07", "Service reading to fault code (proprietary code)", "raw code = proprietary code defined for the unit's controller platform"),
    ("R08", "Ticket proprietary code to fault code", "code cited in the ticket text translated via the configuration's platform"),
    ("R09a", "Ticket line to part", "line part number = catalogue part number"),
    ("R09b", "Returned part to part", "returned part number = catalogue part number"),
    ("R10a", "Ticket line to refurbished part", "line part number = refurbished number; line marked refurbished"),
    ("R10b", "Returned part to refurbished part", "returned part number = refurbished number"),
    ("R11", "Recurrence after repair -> IneffectiveRepair", "same fault in remote monitoring after repair and within 90 days"),
    ("R12", "Repeat ticket -> IneffectiveRepair", "new ticket, same unit and fault, failure within 90 days of the repair"),
    ("R13", "No fault found -> UnnecessaryReplacement", "returned part verdict NO_FAULT_FOUND"),
    ("R14", "Confirmed by monitoring -> MonitoringConfirmedTicket", "same fault in remote monitoring in the 30 days before failure"),
    ("R16", "Component in system", "component one or two levels below a SYSTEM node"),
]


def remove_store(path):
    p = Path(path)
    for q in [p] + [p.with_name(p.name + s) for s in ("-wal", ".wal", "-shm", ".lock")]:
        if q.is_dir():
            shutil.rmtree(q)
        elif q.exists():
            q.unlink()


def build(store=DEFAULT_STORE, verbose=True):
    t0 = time.time()
    log = print if verbose else (lambda *a, **k: None)
    if str(store) != ":memory:":
        Path(store).parent.mkdir(parents=True, exist_ok=True)
        remove_store(store)
    db = connect(store)
    for stmt in read_cypher(ROOT / "graph" / "schema.cypher"):
        try:
            rows(db, stmt)
        except Exception as e:  # index DDL is an optimisation only
            log(f"  (index skipped: {str(e).splitlines()[0][:90]})")
    data = prepare()
    log("Loading CSV files")
    for name, payload in data.items():
        stmts = read_cypher(LOAD_DIR / f"{name}.cypher")
        for i in range(0, len(payload), BATCH):
            for stmt in stmts:
                rows(db, stmt, {"rows": payload[i:i + BATCH]})
        log(f"  {name:<22} {len(payload):>6} rows")
    log("Applying rules")
    rows(db, "UNWIND $rules AS r MERGE (x:Rule {ruleId: r.id}) SET x.name = r.name, x.condition = r.condition, x.cypherFile = r.file",
         {"rules": [dict(id=i, name=n, condition=c, file=next(f.name for f in RULE_DIR.glob(f"{i}_*.cypher")))
                    for i, n, c in RULES_META]})
    for f in sorted(RULE_DIR.glob("R*.cypher")):
        t = time.time()
        for stmt in read_cypher(f):
            rows(db, stmt)
        log(f"  {f.stem:<45} {time.time() - t:5.1f}s")
    summary = rows(db, "MATCH (t:ServiceTicket) RETURN count(t) AS tickets, "
                       "count(CASE WHEN t:IneffectiveRepair THEN 1 END) AS ineffective, "
                       "count(CASE WHEN t:UnnecessaryReplacement THEN 1 END) AS unnecessary, "
                       "count(CASE WHEN t:MonitoringConfirmedTicket THEN 1 END) AS confirmed")[0]
    log(f"Inferred: {summary}")
    close(db)
    log(f"Store written to {store} in {time.time() - t0:.0f}s")
    return summary


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--store", default=str(DEFAULT_STORE), help="Relate store path (.rl file, directory or :memory:)")
    build(ap.parse_args().store)


if __name__ == "__main__":
    main()

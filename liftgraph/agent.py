"""
Natural-language diagnostic agent on top of the Relate store.

The agent is Claude with tools. Each tool is a named query from graph/queries (documented business
question -> Cypher), plus one guarded read-only Cypher tool for anything else. The graph does the
reasoning (comparable units, callbacks, no-fault-found, monitoring confirmation are already in it);
the model only picks the right traversal and explains the numbers.

    export ANTHROPIC_API_KEY=...
    python -m liftgraph.agent "Elevator ELVU0630GLBS77703 shows 2104-7. What should the technician do?"

Optional dependency: pip install anthropic
"""
import argparse, json, os, sys
from . import DEFAULT_STORE
from .db import connect, rows, close
from .queries import catalog

MODEL = os.environ.get("LIFTGRAPH_MODEL", "claude-sonnet-5-5")
WRITE = ("CREATE", "MERGE", "SET ", "DELETE", "REMOVE", "DROP", "LOAD CSV", "DETACH", "FOREACH")
ROW_CAP = 50

SYSTEM = """You are a field-service diagnostic assistant for an elevator fleet. You answer only from the
LiftGraph knowledge graph, through the tools. Never invent numbers.

How the graph works (all already computed by rules when the graph was built):
- Unit = one installed elevator. Units with the same Configuration are COMPARABLE_TO each other (rule R05).
- ServiceTicket = one repair attempt. IneffectiveRepair = the fault came back in remote monitoring within
  90 days, or a new ticket followed for the same fault (rules R11, R12). Effective = not ineffective.
- UnnecessaryReplacement = the replaced part was found without defect by the repair centre (R13).
- MonitoringConfirmedTicket = remote monitoring showed the fault in the 30 days before the failure (R14).
- Fault codes are standard LMS codes like 2104-7. Proprietary controller codes (e.g. 6231 on C60) must be
  translated with resolve_raw_code first.

For a diagnostic question on an elevator: check the unit status, then KBQ-01 (what worked on comparable
units), KBQ-02 (what not to try), KBQ-03 (evidence), the recommendation and the guided procedure.
If the evidence level is INSUFFICIENT say clearly that there is not enough evidence to recommend a repair.
Answer concisely, with the key numbers, in the language of the question."""


def tools_for(cat):
    tools = []
    for q in cat.values():
        props = {p: {"type": "integer" if p == "limit" else "string"} for p in q.param_names}
        if "limit" in q.cypher:
            props["limit"] = {"type": "integer"}
        tools.append(dict(name=q.name, description=f"{q.description} Params: {q.params_doc}",
                          input_schema={"type": "object", "properties": props, "required": list(props)}))
    tools.append(dict(name="read_only_cypher",
                      description="Run any read-only Cypher query on the graph (max 50 rows). Labels: Unit, Configuration, "
                                  "ControllerPlatform, Brand, Series, Component, FaultCode, OemErrorCode, MonitoringEvent, "
                                  "ServiceSession, ServiceReading, ServiceTicket (+ IneffectiveRepair, UnnecessaryReplacement, "
                                  "MonitoringConfirmedTicket), TicketLine, Part, RepairSolution, PartReturnAnalysis, "
                                  "GuidedProcedure, ProcedureStep, Rule. See docs/graph_model.md.",
                      input_schema={"type": "object", "properties": {"cypher": {"type": "string"}}, "required": ["cypher"]}))
    return tools


def call_tool(db, cat, name, args):
    try:
        if name == "read_only_cypher":
            text = args["cypher"]
            if any(w in text.upper() for w in WRITE):
                return {"error": "Only read-only Cypher is allowed."}
            return rows(db, text)[:ROW_CAP]
        return cat[name].run(db, **args)[:ROW_CAP]
    except Exception as e:  # errors go back to the model so it can correct itself
        return {"error": str(e)[:500]}


def ask(question, store=DEFAULT_STORE, verbose=True):
    try:
        import anthropic
    except ImportError:
        sys.exit("pip install anthropic   (the agent is optional: python -m liftgraph.ask demo works without it)")
    client = anthropic.Anthropic()
    cat = catalog()
    tools = tools_for(cat)
    db = connect(store, read_only=True)
    messages = [{"role": "user", "content": question}]
    try:
        for _ in range(12):
            resp = client.messages.create(model=MODEL, max_tokens=1500, system=SYSTEM, tools=tools, messages=messages)
            messages.append({"role": "assistant", "content": resp.content})
            if resp.stop_reason != "tool_use":
                return "".join(b.text for b in resp.content if b.type == "text")
            results = []
            for b in resp.content:
                if b.type == "tool_use":
                    out = call_tool(db, cat, b.name, b.input)
                    if verbose:
                        print(f"  -> {b.name}({json.dumps(b.input)}) : {len(out) if isinstance(out, list) else out}", file=sys.stderr)
                    results.append({"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(out, default=str)})
            messages.append({"role": "user", "content": results})
        return "Stopped after 12 tool rounds."
    finally:
        close(db)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question", nargs="+")
    ap.add_argument("--store", default=str(DEFAULT_STORE))
    a = ap.parse_args()
    print(ask(" ".join(a.question), a.store))


if __name__ == "__main__":
    main()

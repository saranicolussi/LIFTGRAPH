# LiftGraph

**An embedded knowledge graph that tells an elevator technician which repair actually works, built on Relate.**

When an elevator reports a fault, the technician wants to know how the same fault was fixed on similar elevators, and whether that fix lasted. The answer is spread across systems that do not share keys: remote monitoring, the service tool, field-service tickets and the repair centre that tests returned parts. None of them records whether a repair *worked*.

LiftGraph connects those sources around the same elevator and the same fault code inside a single Relate file. Cypher rules then add what no source contains: which repairs were **callbacks** (the fault came back), which replaced parts were **fine all along**, and which tickets were **confirmed by monitoring**. On top of that, a query catalog and an AI agent answer three key business questions in plain language.

> All data is synthetic: brands (Elvara, Stratlift), units, codes and stories are invented, with realistic formats.

## Use case

A field-service engineer stands in front of elevator `ELVU0630GLBS77703`. The door will not close and the controller shows fault `2104-7`. The graph answers:

| Key business question | Answer from the graph |
|---|---|
| **KBQ-01** How was this fault fixed on comparable elevators, and what held? | Door firmware 3.2: 17 repairs, 88% held, €85 · Door belt: 12, 75%, €1,034 · Firmware 3.1: 12, 25% · Light curtain: 15, 13% |
| **KBQ-02** Which repairs should not be tried? | Light curtain (13 of 15 failed; 6 replaced curtains were fine) and firmware 3.1 (9 of 12 failed) |
| **KBQ-03** How strong is the evidence? | 56 tickets on 36 elevators, 53 confirmed by remote monitoring: STRONG |

The elevator still runs door firmware **3.0** (read by the service tool on 28 Nov). The graph's answer: install 3.2 first, the cheapest fix that works. The guided procedure says the same at step 2.

None of these numbers exists in the source data. *Comparable*, *callback*, *no fault found* and *confirmed* are all inferred by rules in the graph.

**Which relationships matter**

```
(:MonitoringEvent)-[:OBSERVED_ON]->(:Unit)<-[:PERFORMED_ON]-(:ServiceSession)      one elevator, three identifiers
(:Unit)-[:COMPARABLE_TO]->(:Unit)                                                   same configuration
(:ServiceTicket)-[:CITES_FAULT_CODE]->(:FaultCode)<-[:MEANS_FAULT_CODE]-(:OemErrorCode)   one fault, many formats
(:ServiceTicket)-[:FOLLOWED_BY_RECURRENCE]->(:MonitoringEvent)                      the fault came back → :IneffectiveRepair
(:ServiceTicket)-[:REPEAT_OF]->(:ServiceTicket)                                     a new ticket followed → :IneffectiveRepair
(:PartReturnAnalysis {verdict:'NO_FAULT_FOUND'})-[:FOR_TICKET]->(:ServiceTicket)    → :UnnecessaryReplacement
```

## How it uses Relate

- **Mode: single file** (`store/liftgraph.rl`).
- **Why this mode:** the graph is a deliverable. One file can be committed, inspected by judges with `relate query -d store/liftgraph.rl`, opened read-only by an agent over MCP, and rebuilt bit-for-bit from the CSV files. The working set (≈27k nodes, ≈80k relationships) fits easily in memory, which is exactly Relate's sweet spot. No server, no account.
- **What the graph models:** 19 node labels and 3 inferred labels across product (brand, series, configuration, controller platform), the installed elevator, components and fault codes, events (remote monitoring, service-tool sessions and readings), repairs (tickets, lines, solutions, parts, returned-part analyses) and guided procedures. Details: [docs/graph_model.md](docs/graph_model.md).

Relate is used in four ways:

1. **Loading**: `liftgraph/build.py` reads 17 CSV files and loads them through parameterised `UNWIND $rows … MERGE/CREATE` statements ([graph/load](graph/load)), in process, through the `relate-db` Python package.
2. **Reasoning as Cypher rules**: 16 rule files ([graph/rules](graph/rules)) materialise inferred relationships and labels, each tagged with `{rule: 'R11'}` so every inference is traceable. A `(:Rule)` node per rule documents them inside the graph.
3. **Answering**: a catalog of 14 named, documented Cypher queries ([graph/queries](graph/queries)) for the KBQs and the follow-up questions.
4. **Agents**: an AI agent calls the catalog as tools (`liftgraph/agent.py`), and `.mcp.json` exposes the same store to Claude Code or any MCP client with `relate serve --mcp stdio --read-only`.

## Setup and run

Prerequisites: Python 3.9+.

```bash
git clone https://github.com/saranicolussi/LIFTGRAPH && cd LIFTGRAPH
pip install -r requirements.txt          # installs relate-db

python -m liftgraph.build                # (optional) rebuild store/liftgraph.rl from data/csv, about a minute
python -m liftgraph.verify               # graph answers == independent Python computation on the CSV files
python -m liftgraph.ask demo             # the guided demo: triage → status → KBQ-01/02/03 → recommendation
```

First result in one command:

```bash
python -m liftgraph.ask kbq01_how_fixed_on_comparable_units equipmentId=ELVU0630GLBS77703 faultCode=2104-7
```

Other entry points:

```bash
python -m liftgraph.ask list                                         # the query catalog
python -m liftgraph.ask unit_history unitId=ELVU0630GLBP56371         # one elevator tells its own story
python -m liftgraph.ask cypher "MATCH (r:Rule) RETURN r.ruleId, r.name, r.condition"

relate query -d store/liftgraph.rl                                   # interactive Cypher shell (Relate CLI)
```

**Natural-language agent** (optional, needs an Anthropic API key):

```bash
pip install anthropic && export ANTHROPIC_API_KEY=...
python -m liftgraph.agent "Elevator ELVU0630GLBS77703 shows fault 2104-7. What should the technician do?"
python -m liftgraph.agent "Is there enough evidence to recommend a repair for 4105-0 on ELVU0800GLAN85796?"
```

**MCP** (Claude Code, Cursor, …): open the repo with the Relate CLI installed. `.mcp.json` starts `relate serve --mcp stdio --database store/liftgraph.rl --read-only`, and [CLAUDE.md](CLAUDE.md) explains the model to the agent.

## Where the data lives

| What | Path |
|---|---|
| Persistent Relate store (single file) | `store/liftgraph.rl` |
| Source CSV files (17 tables, 7 simulated systems) | `data/csv/` |
| Data generator and consistency checks | `data/generator/` |
| Load statements / rules / query catalog | `graph/load/`, `graph/rules/`, `graph/queries/` |
| Expected answers | [docs/expected_answers.md](docs/expected_answers.md) |

## The five stories in the data

| Story | Elevator (equipment id) | Fault | What it shows |
|---|---|---|---|
| S1 | ELVU0630GLBS77703 | 2104-7 door close timeout | Firmware 3.2 holds 88% at €85; light curtain and firmware 3.1 should not be tried |
| S2 | ELVC0450TLBS81831 | 3305-7 brake not releasing | Cleaning is cheap but fails 3 times in 4; replace the actuator. 3306-17 is an early warning |
| S3 | ELVU1600GLAP82753 | 4201-0 inverter overheating | Technicians write proprietary code 6231; the graph translates it. Cheapest fix first: fan and filter, €152, 80% |
| S4 | ELVU0800GLAN85796 | 4105-0 motor overheating | Only 4 tickets: the graph says the evidence is insufficient |
| S5 | STRF0630GLAS77522 | 1520-2 levelling error | Relearning floors fails 2 times in 3; the position sensor holds at a tenth of the cost of new ropes |

## Why a graph, why Relate

The joins across systems and the inferences (*comparable*, *callback*, *confirmed*, *no fault found*) are defined once, as named relationships and labels, and every question reuses them. In SQL they would be re-written in every query. Embedded Relate keeps the whole thing in one file that an agent can open safely read-only, so the diagnostic context travels with the app instead of living behind a server.

The same model works with real data: replace the CSV files with extracts from the real systems and keep model, rules and queries.

## License

Apache-2.0. Synthetic data only; no real brands, customers or personal data.

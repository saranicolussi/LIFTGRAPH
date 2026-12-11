# LiftGraph: guide for AI agents

This repository contains an elevator-fleet diagnostic knowledge graph stored in one Relate file,
`store/liftgraph.rl`. Query it read-only, either through the MCP server declared in `.mcp.json`
(`relate serve --mcp stdio --database store/liftgraph.rl --read-only`) or with the CLI:
`relate --json -d store/liftgraph.rl "<cypher>"`. Do not write to the store; rebuild it with
`python -m liftgraph.build` if needed.

## What is already inferred in the graph (do not recompute)

- `(:Unit)-[:COMPARABLE_TO]->(:Unit)`: same `Configuration` (rule R05).
- `:IneffectiveRepair` on `ServiceTicket`: the fault came back in remote monitoring within 90 days of the repair (R11, evidence in `FOLLOWED_BY_RECURRENCE`) or a new ticket for the same fault followed (R12, `REPEAT_OF`). A repair is effective when it is not ineffective. Industry name: callback.
- `:UnnecessaryReplacement`: the replaced part came back NO_FAULT_FOUND from the repair centre (R13).
- `:MonitoringConfirmedTicket`: remote monitoring showed the fault in the 30 days before the failure (R14).
- Proprietary controller codes are already translated: `ServiceReading-[:READS_FAULT_CODE]->FaultCode` (R06, R07), `ServiceTicket-[:CITES_FAULT_CODE]->FaultCode` (R08).
- `MATCH (r:Rule) RETURN r` lists every rule with its condition.

## The three key business questions

Use the ready-made, tested queries in `graph/queries/` (each file documents its parameters):

| Question | File |
|---|---|
| KBQ-01 How was this fault fixed on comparable units, and what held? | `kbq01_how_fixed_on_comparable_units.cypher` |
| KBQ-02 Which repairs should not be tried? | `kbq02_repairs_not_to_try.cypher` |
| KBQ-03 How strong is the evidence? | `kbq03_strength_of_evidence.cypher` |
| Cheapest fix that works | `recommend_repair.cypher` |
| What is happening now on a unit | `unit_status_now.cypher` |
| Translate a raw / proprietary code | `resolve_raw_code.cypher` |

Pattern for KBQ-01:

```cypher
MATCH (m0:Unit {equipmentId: $equipmentId})-[:COMPARABLE_TO]->(m:Unit)
MATCH (t:ServiceTicket)-[:CONCERNS_UNIT]->(m)
MATCH (t)-[:CITES_FAULT_CODE]->(:FaultCode {faultCode: $faultCode})
MATCH (t)-[:APPLIED_SOLUTION]->(s:RepairSolution)
WITH s, count(DISTINCT t) AS repairs, count(DISTINCT CASE WHEN t:IneffectiveRepair THEN t END) AS ineffective
RETURN s.solutionCode, s.solutionName, s.indicativeCostEur, repairs, repairs - ineffective AS effective
```

## Identifiers

One elevator has three identifiers: `equipmentId` (17 chars, remote monitoring), `unitTag` (9 chars, typed in the service tool) and `unitCode` (10 digits, tickets). All three are properties of `Unit`. Dates are ISO strings (`2026-11-28`) and compare as strings.

## Answering style

Quote the numbers from the graph, say which solution to try first and which to avoid, and say plainly when the evidence level is INSUFFICIENT. All data is synthetic.

Full model: `docs/graph_model.md`. Expected answers: `docs/expected_answers.md`.

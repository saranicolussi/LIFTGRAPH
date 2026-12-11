# Devpost submission text

**Project name:** LiftGraph

**Tagline:** An embedded knowledge graph that tells an elevator technician which repair actually works.

## Inspiration
In field service the same fault gets "fixed" again and again: a cheap fix is tried, the fault comes back, a part is swapped, the part turns out to be fine. The evidence of what really works exists, but it is scattered across remote monitoring, service tools, tickets and the repair centre, and no system records whether a repair held. We had built this kind of diagnostic knowledge graph for heavy machinery; elevators have all the same ingredients: an installed fleet, many configurations, controller error codes, remote monitoring, technicians' free-text notes and the fault → repair → outcome loop.

## What it does
Given an elevator and a fault code, LiftGraph answers three key business questions from connected data: how was this fault fixed on comparable elevators and what held (KBQ-01), which repairs should not be tried (KBQ-02), and how strong the evidence is (KBQ-03). It recommends the cheapest fix that works, shows the guided procedure, triages the fleet, translates proprietary controller codes, and says "not enough evidence" when that is the honest answer.

## What connects to what
Remote-monitoring events, service-tool sessions and tickets each identify the elevator differently (equipment id, unit tag, unit code) and write the fault differently (standard code, service-tool format, proprietary code). Rules connect them to the same `Unit` and `FaultCode`. Units with the same configuration become `COMPARABLE_TO`. Tickets followed by a recurrence in monitoring or by a repeat ticket become `:IneffectiveRepair`; tickets whose part came back with no fault found become `:UnnecessaryReplacement`; tickets preceded by monitoring alarms become `:MonitoringConfirmedTicket`.

## How we built it
Relate in single-file mode (`store/liftgraph.rl`) through the `relate-db` Python package. 17 synthetic CSV tables imitating 7 source systems are loaded with parameterised Cypher. 16 Cypher rule files materialise the inferences, each tagged with its rule id, and a `(:Rule)` node per rule documents them in the graph. A catalog of 14 documented Cypher queries answers the questions, an AI agent uses the catalog as tools, and `.mcp.json` exposes the store read-only over Relate's MCP server. `liftgraph.verify` compares every graph answer with an independent Python computation on the CSV files.

## Challenges
Moving from query-time reasoning to materialised Cypher rules meant making rule order explicit (identity resolution before code translation before outcome inference) and keeping every inference traceable.

## What's next
Real extracts instead of synthetic CSVs, the WebAssembly build for an in-browser view of a unit's history, and `relate pull` to slice a fleet subgraph from a central Neo4j instance into each technician's app.

**Built with:** Relate, Cypher, Python, MCP, Claude.
**GitHub topics:** `relate`, `relate-neo4j-hackathon`.

**Repo:** https://github.com/saranicolussi/LIFTGRAPH
**Video:** https://youtu.be/iCc39OXkoic


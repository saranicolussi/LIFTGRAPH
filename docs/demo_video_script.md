# Demo video script (about 1:45)

Screen share of a terminal, plus the README. Commands are in `python -m liftgraph.ask demo` order.

| Time | On screen | Voice-over |
|---|---|---|
| 0:00–0:15 | README top, the relationship sketch | "An elevator shows a fault. The technician wants to know what fixed it on similar elevators, and whether that fix lasted. The data is in four systems that don't share keys, and none of them says if a repair worked. LiftGraph puts it all in one Relate file." |
| 0:15–0:25 | `ls -lh store/` and `python -m liftgraph.verify` scrolling to ALL CHECKS PASSED | "One file, embedded, no server. Sixteen Cypher rules turn raw records into callbacks, unnecessary replacements and monitoring-confirmed tickets, and every number is checked against an independent computation." |
| 0:25–0:40 | `ask demo`, step 1 fleet_open_cases | "First, triage: elevators with an out-of-service fault this month and no ticket yet." |
| 0:40–0:55 | step 2 unit_status_now | "Elevator ELVU0630…: door close timeout 2104-7 in remote monitoring since the 14th. The service tool, which knows the unit by a different tag, shows door firmware 3.0. The graph joins the two." |
| 0:55–1:20 | steps 3–5 KBQ-01/02/03 | "On 36 comparable elevators: firmware 3.2 held 88% of the time at 85 euros. Replacing the light curtain failed 13 times out of 15, and 6 curtains came back from the repair centre with no fault. The evidence: 56 tickets, 53 confirmed by monitoring. Strong." |
| 1:20–1:30 | step 6 recommend_repair + step 7 procedure step 2 | "Recommendation: cheapest fix that works, firmware 3.2, which is exactly what the guided procedure says." |
| 1:30–1:40 | `python -m liftgraph.agent "...4105-0 on ELVU0800GLAN85796?"` | "Ask in plain language: the agent calls the same graph queries, and when there are only four cases it says the evidence is not enough." |
| 1:40–1:45 | `.mcp.json` | "The same file is an MCP server for any coding agent, read-only. Context, connected." |

Recording tips: run `python -m liftgraph.build` before recording, use a large terminal font, and cut the build time out of the video.

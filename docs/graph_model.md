# LiftGraph graph model

LiftGraph is the elevator version of a tractor-diagnostics knowledge graph originally designed on an RDF platform with query-time reasoning. Here the same model runs on **Relate**: the classes became labels, the object properties became relationships, and the 16 inference rules became Cypher statements that are materialised when the store is built.

## From tractors to elevators

| Tractor diagnostics | Elevator diagnostics (this project) |
|---|---|
| Machine, identified by VIN / PIN / unit code | `Unit`, identified by equipment id (remote monitoring) / unit tag (service tool) / unit code (tickets) |
| Tech type: model, transmission, homologation | `Configuration`: model, load, speed, drive type, door type |
| Engine platform, shared across brands, with proprietary DTC codes | `ControllerPlatform` (C20, C40, C60), shared across brands, with proprietary error codes |
| Telematics fault days (SPN-FMI) | `MonitoringEvent`: remote-monitoring fault days (standard LMS signal-mode codes, e.g. `2104-7`) |
| Workshop diagnostic session and readings | `ServiceSession`, `ServiceReading`: field service tool, with module firmware version |
| Warranty claim | `ServiceTicket`: field-service ticket (warranty or maintenance contract) |
| Repair that did not hold | `:IneffectiveRepair`, the elevator-industry **callback** |
| Dealer | Service branch (code only) |
| Part returned to the quality lab | `PartReturnAnalysis`: repair-centre verdict on a returned part or board |
| Remanufactured part (number + R) | Refurbished part or board (number + R) |

## Node labels

| Area | Labels | Key property |
|---|---|---|
| Product | `Brand`, `Series`, `Configuration`, `ControllerPlatform` | brandCode, seriesCode, configCode, platformCode |
| Installed base | `Unit` | unitCode (also equipmentId, unitTag) |
| Components and faults | `Component`, `FaultCode`, `OemErrorCode` | componentCode, faultCode, oemErrorCode + platform |
| Events | `MonitoringEvent`, `ServiceSession`, `ServiceReading` | recordId, sessionId, readingId |
| Repair | `ServiceTicket`, `TicketLine`, `RepairSolution`, `Part`, `PartReturnAnalysis` | ticketNumber, lineId, solutionCode, partNumber, analysisId |
| Procedures | `GuidedProcedure`, `ProcedureStep` | procedureId, stepId |
| Documentation | `Rule` | ruleId |
| **Inferred labels** (on `ServiceTicket`) | `IneffectiveRepair`, `UnnecessaryReplacement`, `MonitoringConfirmedTicket` | |

## Relationships

| Relationship | From → To | Origin |
|---|---|---|
| OF_BRAND | Series → Brand | file 01 |
| IN_SERIES | Configuration → Series | file 01 |
| HAS_CONTROLLER_PLATFORM | Configuration → ControllerPlatform | file 01 |
| HAS_CONFIGURATION | Unit → Configuration | file 02 |
| HAS_CONTROLLER_PLATFORM | Unit → ControllerPlatform | rule R04 |
| COMPARABLE_TO | Unit → Unit | rule R05 |
| PART_OF | Component → Component | file 03 |
| IN_SYSTEM | Component → Component | rule R16 |
| AFFECTS_COMPONENT | FaultCode → Component | file 04 |
| DEFINED_FOR_PLATFORM, MEANS_FAULT_CODE | OemErrorCode → ControllerPlatform, FaultCode | file 06 |
| REPORTS_FAULT_CODE | MonitoringEvent → FaultCode | file 05 |
| OBSERVED_ON | MonitoringEvent → Unit | rule R01 |
| PERFORMED_ON | ServiceSession → Unit | rule R02 |
| IN_SESSION | ServiceReading → ServiceSession | file 07 |
| READS_FAULT_CODE | ServiceReading → FaultCode | rules R06, R07 |
| IN_COMPONENT | Part → Component | file 08 |
| TARGETS_COMPONENT, MAIN_PART | RepairSolution → Component, Part | file 09 |
| CONCERNS_UNIT, CLASSIFIED_AS, APPLIED_SOLUTION | ServiceTicket → Unit, Configuration, RepairSolution | files 10, 12 |
| CITES_FAULT_CODE | ServiceTicket → FaultCode | file 12 (AI text extraction) and rule R08 |
| FAILED_COMPONENT, CAUSAL_PART | ServiceTicket → Component, Part | file 11 |
| PART_OF_TICKET | TicketLine → ServiceTicket | file 11 |
| REFERS_TO_PART | TicketLine / PartReturnAnalysis → Part | rules R09a, R09b, R10a, R10b |
| FOR_TICKET | PartReturnAnalysis → ServiceTicket | file 13 |
| FOLLOWED_BY_RECURRENCE | ServiceTicket → MonitoringEvent | rule R11 |
| REPEAT_OF / FOLLOWED_BY_REPEAT_TICKET | ServiceTicket → ServiceTicket | rule R12 |
| FOR_FAULT_CODE, STEP_OF | GuidedProcedure → FaultCode, ProcedureStep → GuidedProcedure | file 14 |

Every relationship created by a rule carries `{rule: 'Rxx'}`.

## Rules

| Rule | In words |
|---|---|
| R01 | IF the equipment id sent by remote monitoring = equipment id of a unit THEN the event was observed on that unit |
| R02 | IF the unit tag typed in the service tool = tag of a unit THEN the session was on that unit |
| R04 | IF unit → configuration → controller platform THEN the unit has that platform |
| R05 | IF two different units share the configuration THEN they are comparable |
| R06 | IF the raw service-tool code = service-tool format of a fault code (`2104.7`) THEN the reading refers to it |
| R07 | IF the raw code is a proprietary code of the unit's platform (`6231` on C60) THEN the reading refers to the equivalent standard code |
| R08 | IF the ticket text cites only a proprietary code THEN the ticket cites the equivalent standard code |
| R09a/b | IF a line / returned part number = catalogue number THEN it refers to that part |
| R10a/b | IF the number is the refurbished number (base + R) THEN it refers to the base part (line marked refurbished) |
| R11 | IF after the repair, within 90 days, the same unit sends the same code again THEN **IneffectiveRepair** |
| R12 | IF a new ticket on the same unit and code has its failure within 90 days of the repair THEN repeat ticket, previous repair **IneffectiveRepair** |
| R13 | IF the returned part was NO_FAULT_FOUND THEN **UnnecessaryReplacement** |
| R14 | IF the same code was in remote monitoring in the 30 days before the failure THEN **MonitoringConfirmedTicket** |
| R16 | IF a component is one or two levels below a SYSTEM node THEN it belongs to that system |

A repair is **effective** when it is not ineffective. Success rate of a solution = (tickets − ineffective) / tickets. R03 and R15 do not exist (numbering kept from the original model).

**Materialised versus query-time reasoning.** The original platform applied rules at query time. Relate has no reasoner, so rules run once at build time, in dependency order (R01/R02/R04 before R07, R08 before R11/R12). The trade-off is explicit: answers are instant and the inferences can be inspected in the file, but the store must be rebuilt when the source data changes, which `python -m liftgraph.build` does from scratch in about a minute.

## CSV files → graph

| File | Simulated system | Rows | Feeds |
|---|---|---|---|
| 01_prd_product_catalog | Product master | 8 | Brand, Series, ControllerPlatform, Configuration |
| 02_prd_unit_registry | Installed base | 420 | Unit |
| 03_ref_component_tree | Component tree | 57 | Component |
| 04_ref_fault_code_dictionary (+04b) | Fault dictionary | 15 | FaultCode (+ service-tool format) |
| 05_mon_fault_days | Remote monitoring | 21,572 | MonitoringEvent |
| 06_ref_oem_code_crossref | Code cross-reference | 39 | OemErrorCode |
| 07_svc_tool_fault_readings | Field service tool | 1,800 | ServiceSession, ServiceReading |
| 08_prt_part_master (+08b) | Parts master | 42 | Part (+ refurbished number) |
| 09_ref_repair_solution_catalog | Normalised solutions | 27 | RepairSolution |
| 10_fsm_ticket_header (+10b) | Field-service management | 662 | ServiceTicket (+ monitoring window) |
| 11_fsm_ticket_position | Field-service management | 1,693 | TicketLine, failed component, causal part |
| 12_ai_ticket_text_extraction | AI extraction from ticket text | 662 | ServiceTicket: fault code, solution, symptom |
| 13_qlt_part_return_analysis | Repair centre | 337 | PartReturnAnalysis |
| 14_svc_guided_procedure_steps | Guided procedures | 26 | GuidedProcedure, ProcedureStep |

The three "b" files are small helper tables kept from the original design, where rules could compare values but not transform them (strip a trailing R, subtract 30 days from a date). In Relate, dates are stored as ISO strings and compared as strings.

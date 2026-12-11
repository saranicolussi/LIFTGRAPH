# Expected answers

Computed by `liftgraph/reference.py` directly from the CSV files, independently of the graph. `python -m liftgraph.verify` checks that the Cypher queries on the Relate store return the same numbers.

Comparable units = same configuration, protagonist excluded. Ineffective = fault back in remote monitoring within 90 days of the repair, or a new ticket for the same fault on the same unit within 90 days.

Whole graph: 662 tickets on 420 elevators · 118 IneffectiveRepair · 57 UnnecessaryReplacement · 408 MonitoringConfirmedTicket.

## S1 · Door close timeout · `ELVU0630GLBS77703` · `2104-7`

KBQ-03: 56 tickets on 36 units, 53 confirmed by monitoring, 13 parts analysed, 7 no fault found, from 2023-05-30 to 2026-07-03 → **STRONG**.

| Solution | Repairs | Effective | Ineffective | Success | Part NFF | Indicative cost |
|---|---|---|---|---|---|---|
| DOOR-FW32 Door operator firmware update to v3.2 | 17 | 15 | 2 | 88% | 0 | €85 |
| DOOR-BELT Replace door drive belt and pulleys | 12 | 9 | 3 | 75% | 1 | €1,034 |
| DOOR-FW31 Door operator firmware update to v3.1 | 12 | 3 | 9 | 25% | 0 | €85 |
| DOOR-LC Replace light curtain | 15 | 2 | 13 | 13% | 6 | €512 |

KBQ-02 (not to try): DOOR-FW31, DOOR-LC · Recommendation (cheapest with ≥5 repairs and ≥70%): DOOR-FW32

## S2 · Machine brake not releasing · `ELVC0450TLBS81831` · `3305-7`

KBQ-03: 45 tickets on 30 units, 42 confirmed by monitoring, 16 parts analysed, 3 no fault found, from 2023-03-05 to 2026-06-26 → **STRONG**.

| Solution | Repairs | Effective | Ineffective | Success | Part NFF | Indicative cost |
|---|---|---|---|---|---|---|
| BRK-ACT Replace brake actuator | 21 | 19 | 2 | 90% | 0 | €842 |
| BRK-ADJ Clean and adjust machine brake | 16 | 4 | 12 | 25% | 0 | €185 |
| BRK-LIN Replace brake linings | 8 | 2 | 6 | 25% | 3 | €1,814 |

KBQ-02 (not to try): BRK-ADJ, BRK-LIN · Recommendation (cheapest with ≥5 repairs and ≥70%): BRK-ACT

## S3 · Inverter overheating (proprietary code 6231) · `ELVU1600GLAP82753` · `4201-0`

KBQ-03: 30 tickets on 22 units, 30 confirmed by monitoring, 18 parts analysed, 9 no fault found, from 2023-06-01 to 2026-06-26 → **STRONG**.

| Solution | Repairs | Effective | Ineffective | Success | Part NFF | Indicative cost |
|---|---|---|---|---|---|---|
| INV-UNIT Replace drive inverter | 7 | 7 | 0 | 100% | 2 | €2,396 |
| INV-FAN Replace inverter cooling fan and filter | 15 | 12 | 3 | 80% | 2 | €152 |
| INV-THS Replace heatsink thermistor board | 8 | 1 | 7 | 13% | 5 | €676 |

KBQ-02 (not to try): INV-THS · Recommendation (cheapest with ≥5 repairs and ≥70%): INV-FAN

## S4 · Motor overheating (weak evidence) · `ELVU0800GLAN85796` · `4105-0`

KBQ-03: 4 tickets on 3 units, 2 confirmed by monitoring, 1 parts analysed, 0 no fault found, from 2024-07-15 to 2026-01-26 → **INSUFFICIENT**.

| Solution | Repairs | Effective | Ineffective | Success | Part NFF | Indicative cost |
|---|---|---|---|---|---|---|
| DRV-FAN Replace motor fan thermal switch | 2 | 2 | 0 | 100% | 0 | €551 |
| DRV-CLN Clean motor and drive ventilation | 2 | 1 | 1 | 50% | 0 | €128 |

KBQ-02 (not to try): none · Recommendation (cheapest with ≥5 repairs and ≥70%): none, evidence too thin

## S5 · Levelling error (Stratlift) · `STRF0630GLAS77522` · `1520-2`

KBQ-03: 28 tickets on 18 units, 27 confirmed by monitoring, 12 parts analysed, 2 no fault found, from 2023-08-27 to 2026-06-15 → **STRONG**.

| Solution | Repairs | Effective | Ineffective | Success | Part NFF | Indicative cost |
|---|---|---|---|---|---|---|
| LVL-SNS Replace car position sensor | 10 | 8 | 2 | 80% | 1 | €308 |
| LVL-RPL Replace hoist ropes | 7 | 5 | 2 | 71% | 1 | €3,220 |
| LVL-CAL Relearn floor positions with service tool | 11 | 4 | 7 | 36% | 0 | €85 |

KBQ-02 (not to try): LVL-CAL · Recommendation (cheapest with ≥5 repairs and ≥70%): LVL-SNS

## Other questions

| Question | Expected |
|---|---|
| `unit_status_now` ELVU0630GLBS77703 since 2026-11-01 | 2104-7 in remote monitoring on 14, 22, 25, 27 Nov (plus 3306-17 on 2 and 3 Nov); service tool 2026-11-28: door operator firmware 3.0, raw code 2104.7 ACTIVE |
| `resolve_raw_code` ULAP82753 / 6231 | proprietary code on C60 → 4201-0 drive inverter heatsink temperature too high |
| `unit_history` ELVU0630GLBP56371 | 2104-7: light curtain (did not hold, part no fault found) → firmware 3.1 (did not hold) → door belt (held) |
| `nff_parts` | Light curtain pair for 2104-7: 10 · heatsink thermistor board for 4201-0: 8 |
| `co_occurring_faults` 3305-7 | 3306-17 (brake release slower than expected) before 40 of 64 brake tickets |
| `parts_replaced_together` door drive belt | clamp kit and tensioner clip set in all 22 tickets |
| `fleet_open_cases` since 2026-11-01 | the five protagonists are among the top seven (4201-0, 4105-0, 3305-7 first) |
| `guided_procedure` 2104-7 | 6 steps; step 2 says install firmware 3.2 before replacing any component |

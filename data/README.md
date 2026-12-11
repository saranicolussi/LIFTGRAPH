# Synthetic data

All values are invented. `generator/generate_data.py` builds one coherent world and writes it as 17 tables that imitate separate systems (product master, installed base, remote monitoring, field service tool, field-service management, AI text extraction, repair centre). The seed is fixed, so the files are always the same. `generator/checks.py` verifies link integrity, chronology, the absence of real brand names and that the outcome derived from the files matches the generator's ground truth.

```bash
python3 data/generator/generate_data.py data/csv
python3 data/generator/checks.py
```

**The world in short:** 2 brands (Elvara, Stratlift), 4 series, 8 configurations, 3 controller platforms (C20, C40 shared by both brands, C60 with proprietary codes on the service tool), 420 elevators installed 2021–2025, 85% with remote monitoring, data up to 2026-11-30.

**Key formats:** the same elevator has an `equipment_id` (17 chars, remote monitoring), a `unit_tag` (9 chars = 4th char + last 8 of the equipment id, typed in the service tool) and a `unit_code` (10 digits, tickets). Fault codes use a fictional standard "LMS signal-mode" format (`2104-7`; `2104.7` on the service tool); on C60 controllers the service tool and technicians use proprietary codes (`6231`), translated through `06_ref_oem_code_crossref`. Refurbished parts carry the base number plus `R`. `failure_code` has 14 chars: system (2) + `0` + assembly (7) + failure mode (3) + `1`.

**Conventions:** UTF-8, comma separator, ISO dates, `true`/`false`, empty = absent, amounts in EUR, branches as codes only, no personal data.

`generator/_facts.json` holds the generator's ground truth and is used only by the checks; it is never loaded into the graph.

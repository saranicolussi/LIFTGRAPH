#!/usr/bin/env python3
"""
Synthetic data generator for the LiftGraph demo: elevator fleet diagnostics.

It builds ONE coherent fictional world (brands, configurations, installed elevators, error codes,
remote-monitoring events, service-tool sessions, field-service tickets, spare parts, returned-part
analyses) and writes it as 17 CSV tables that imitate different source systems that do not share keys.
Every value is invented. Brands, codes and stories are fictional.

Usage:  python3 generate_data.py [output_dir]
The seed is fixed: re-running the script produces exactly the same files.
"""
import csv, os, sys, random, json
from datetime import date, datetime, timedelta
from collections import defaultdict, Counter

SEED = int(os.environ.get("LIFTGRAPH_SEED", "7"))
R = random.Random(SEED)
CUTOFF = date(2026, 11, 30)          # last day covered by the data
MON_START = date(2023, 1, 1)         # start of remote-monitoring history
FOLLOW_UP_DAYS = 90                  # observation window after a repair
LABOUR_RATE = {"IT": 62, "FR": 74, "DE": 81, "ES": 58, "PL": 45, "GB": 76}
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "csv")


def rdate(a, b):
    return a + timedelta(days=R.randint(0, max(0, (b - a).days)))


def wchoice(weights):
    items = [(k, w) for k, w in weights.items() if w > 0]
    tot = sum(w for _, w in items)
    x = R.uniform(0, tot)
    for k, w in items:
        x -= w
        if x <= 0:
            return k
    return items[-1][0]


# ------------------------------------------------------------------------------------------------
# 1. Reference data
# ------------------------------------------------------------------------------------------------
COMPONENTS = [
    # code, name, level, parent
    ("10", "Drive and traction machine", "SYSTEM", ""),
    ("1001", "Drive control", "SUBSYSTEM", "10"),
    ("10011IV", "Drive inverter", "ASSEMBLY", "1001"),
    ("10012TS", "Inverter heatsink thermistor board", "ASSEMBLY", "1001"),
    ("1002", "Traction machine", "SUBSYSTEM", "10"),
    ("10021TM", "Traction motor", "ASSEMBLY", "1002"),
    ("10022MF", "Motor cooling fan and thermal switch", "ASSEMBLY", "1002"),
    ("1004", "Machine brake", "SUBSYSTEM", "10"),
    ("10041BA", "Brake actuator", "ASSEMBLY", "1004"),
    ("10042BL", "Brake linings", "ASSEMBLY", "1004"),
    ("10043BM", "Brake monitoring switches", "ASSEMBLY", "1004"),
    ("1005", "Drive cooling", "SUBSYSTEM", "10"),
    ("10051CF", "Inverter cooling fan and filter", "ASSEMBLY", "1005"),
    ("11", "Door system", "SYSTEM", ""),
    ("1101", "Door control", "SUBSYSTEM", "11"),
    ("11011DO", "Door operator controller", "ASSEMBLY", "1101"),
    ("1102", "Car door mechanics", "SUBSYSTEM", "11"),
    ("11021DB", "Door drive belt and pulleys", "ASSEMBLY", "1102"),
    ("11022HR", "Car door hanger rollers", "ASSEMBLY", "1102"),
    ("1103", "Door safety edge", "SUBSYSTEM", "11"),
    ("11031LC", "Light curtain", "ASSEMBLY", "1103"),
    ("1104", "Landing doors", "SUBSYSTEM", "11"),
    ("11041LI", "Landing door interlock", "ASSEMBLY", "1104"),
    ("11042LR", "Landing door hanger rollers", "ASSEMBLY", "1104"),
    ("11043DP", "Door panels", "ASSEMBLY", "1104"),
    ("12", "Controller and electronics", "SYSTEM", ""),
    ("1201", "Main control", "SUBSYSTEM", "12"),
    ("12011MC", "Main controller board", "ASSEMBLY", "1201"),
    ("1202", "Controller cabinet", "SUBSYSTEM", "12"),
    ("12021CF", "Cabinet cooling fan", "ASSEMBLY", "1202"),
    ("1203", "Power supply", "SUBSYSTEM", "12"),
    ("12031UP", "Emergency battery unit", "ASSEMBLY", "1203"),
    ("13", "Safety system", "SYSTEM", ""),
    ("1301", "Safety circuit", "SUBSYSTEM", "13"),
    ("13011SR", "Safety relay", "ASSEMBLY", "1301"),
    ("1302", "Overspeed protection", "SUBSYSTEM", "13"),
    ("13021OG", "Overspeed governor", "ASSEMBLY", "1302"),
    ("14", "Car and hoistway", "SYSTEM", ""),
    ("1401", "Car positioning", "SUBSYSTEM", "14"),
    ("14011PS", "Car position sensor", "ASSEMBLY", "1401"),
    ("14012PT", "Position tape", "ASSEMBLY", "1401"),
    ("1402", "Suspension", "SUBSYSTEM", "14"),
    ("14021HR", "Hoist ropes", "ASSEMBLY", "1402"),
    ("1403", "Guiding", "SUBSYSTEM", "14"),
    ("14031GS", "Guide shoes", "ASSEMBLY", "1403"),
    ("1404", "Load weighing", "SUBSYSTEM", "14"),
    ("14041LW", "Load weighing device", "ASSEMBLY", "1404"),
    ("15", "Signalling and fixtures", "SYSTEM", ""),
    ("1501", "Car operating panel", "SUBSYSTEM", "15"),
    ("15011CP", "Car operating panel button board", "ASSEMBLY", "1501"),
    ("1502", "Landing fixtures", "SUBSYSTEM", "15"),
    ("15021HB", "Hall call buttons", "ASSEMBLY", "1502"),
    ("16", "Car comfort", "SYSTEM", ""),
    ("1601", "Car lighting", "SUBSYSTEM", "16"),
    ("16011LP", "Car LED lighting panel", "ASSEMBLY", "1601"),
    ("1602", "Car ventilation", "SUBSYSTEM", "16"),
    ("16021VF", "Car ventilation fan", "ASSEMBLY", "1602"),
]
COMP = {c[0]: c for c in COMPONENTS}


def system_of(code):
    while COMP[code][3]:
        code = COMP[code][3]
    return code


# Controller platforms play the role of engine platforms: shared across brands, each with its own
# proprietary error codes. Module addresses: 0 main controller, 1 door operator, 2 drive inverter, 4 car I/O.
PLATFORMS = {
    "C20": dict(desc="C20 relay-hybrid controller for geared traction", sw={0: "2.3", 1: "1.7", 2: "5.0"}, display="LMS"),
    "C40": dict(desc="C40 microprocessor controller for MRL gearless", sw={0: "3.6", 1: "3.0", 2: "4.4"}, display="LMS"),
    "C60": dict(desc="C60 high-rise controller with regenerative drive", sw={0: "5.1", 1: "2.9", 2: "6.2"}, display="OEM"),
}
BRANDS = {"ELV": "Elvara", "STR": "Stratlift"}
SERIES = {  # code: (brand, name, equipment-id prefix, letter)
    "UR": ("ELV", "Urbano series", "ELV", "U"),
    "CL": ("ELV", "Classica series", "ELV", "C"),
    "FX": ("STR", "Flexa series", "STR", "F"),
    "TD": ("STR", "Tradia series", "STR", "T"),
}
CONFIGS = [
    # code, series, model_code, model_name, platform, load kg, speed m/s, drive, door, id digits, n_units
    ("510063001", "UR", "UR630", "Urbano 630", "C40", 630, 1.0, "MRL_GEARLESS", "SIDE_2_PANEL", "0630", 64),
    ("510080001", "UR", "UR800", "Urbano 800", "C40", 800, 1.6, "MRL_GEARLESS", "CENTRE_2_PANEL", "0800", 52),
    ("510160001", "UR", "UR1600", "Urbano 1600", "C60", 1600, 2.5, "GEARLESS_TRACTION", "CENTRE_4_PANEL", "1600", 48),
    ("510045001", "CL", "CL450", "Classica 450", "C20", 450, 1.0, "GEARED_TRACTION", "SIDE_2_PANEL", "0450", 60),
    ("520063001", "FX", "FX630", "Flexa 630", "C40", 630, 1.0, "MRL_GEARLESS", "SIDE_2_PANEL", "0630", 56),
    ("520100001", "FX", "FX1000", "Flexa 1000", "C40", 1000, 1.6, "MRL_GEARLESS", "CENTRE_2_PANEL", "1000", 44),
    ("520200001", "FX", "FX2000", "Flexa 2000 Bed", "C60", 2000, 2.0, "GEARLESS_TRACTION", "SIDE_3_PANEL", "2000", 40),
    ("520045001", "TD", "TD450", "Tradia 450", "C20", 450, 1.0, "GEARED_TRACTION", "SIDE_2_PANEL", "0450", 56),
]
CFG = {t[0]: t for t in CONFIGS}

MODE_DESC = {
    0: "Data valid but above normal operating range - most severe level",
    1: "Data valid but below normal operating range - most severe level",
    2: "Data erratic, intermittent or incorrect",
    3: "Voltage above normal, or shorted to high source",
    7: "Mechanical system not responding or out of adjustment",
    17: "Data valid but below normal operating range - least severe level",
    18: "Data valid but below normal operating range - moderately severe level",
    31: "Condition exists",
}
MODULES = {0: "Main controller", 1: "Door operator", 2: "Drive inverter", 4: "Car I/O board"}
# fault_code: (signal, mode, signal description, fault description, component, module, severity, alarm class, shutdown)
FAULTS = {
    "2104-7": (2104, 7, "Car door close cycle", "Car door not closed within monitored time", "1101", 1, "High", "A", True),
    "3305-7": (3305, 7, "Machine brake release", "Machine brake not releasing as commanded", "1004", 0, "High", "A", True),
    "4201-0": (4201, 0, "Drive inverter heatsink temperature", "Drive inverter heatsink temperature too high", "1001", 2, "High", "A", True),
    "4105-0": (4105, 0, "Traction motor winding temperature", "Traction motor winding temperature too high", "1002", 2, "High", "A", True),
    "1520-2": (1520, 2, "Car position reference", "Car stopping outside levelling zone", "1401", 0, "Medium", "B", False),
    "3306-17": (3306, 17, "Machine brake release time", "Brake release slower than expected", "10043BM", 0, "Medium", "B", False),
    "2120-31": (2120, 31, "Door reversal by light curtain", "Door reopened by obstruction", "11031LC", 1, "Low", "C", False),
    "4202-31": (4202, 31, "Mains supply quality", "Mains phase imbalance detected", "1203", 2, "Medium", "B", False),
    "2111-2": (2111, 2, "Light curtain beam status", "Light curtain signal erratic", "11031LC", 1, "Medium", "B", False),
    "1610-18": (1610, 18, "Emergency battery voltage", "Emergency battery voltage low", "12031UP", 0, "Low", "C", False),
    "4110-0": (4110, 0, "Controller cabinet temperature", "Controller cabinet temperature too high", "1202", 0, "High", "A", True),
    "1305-1": (1305, 1, "Safety circuit voltage", "Safety circuit voltage too low", "13011SR", 0, "High", "A", True),
    "2130-7": (2130, 7, "Landing door interlock", "Landing door interlock not engaging", "11041LI", 1, "Medium", "A", True),
    "5201-2": (5201, 2, "Car load weighing signal", "Load weighing signal erratic", "14041LW", 4, "Medium", "B", False),
    "5310-3": (5310, 3, "Car operating panel input", "Car panel button input stuck high", "15011CP", 4, "Medium", "C", False),
}

# Part families and parts ---------------------------------------------------------------------
FAMILIES = {
    "210": "Sensors and safety devices", "220": "Electronic control boards", "310": "Drive components",
    "320": "Brake components", "330": "Door components", "340": "Filters and fans",
    "350": "Seals, clips and small kits", "360": "Cooling components", "410": "Motor components",
    "420": "Suspension and guiding", "510": "Electrical components", "610": "Car interior components",
    "700": "Lubricants and consumables",
}
PARTS_DEF = [
    # key, description, family, component, unit price EUR, refurbished version available
    ("MC_BOARD", "Main controller board", "220", "12011MC", 1450, True),
    ("DO_CTRL", "Door operator controller", "220", "11011DO", 1250, True),
    ("INV", "Drive inverter", "310", "10011IV", 1950, True),
    ("LC_PAIR", "Light curtain pair", "210", "11031LC", 410, False),
    ("LC_CABLE", "Light curtain cable set", "510", "11031LC", 65, False),
    ("DOOR_BELT", "Door drive belt and pulley set", "330", "11021DB", 780, False),
    ("BELT_CLAMP", "Door belt clamp kit", "350", "11021DB", 24, False),
    ("BELT_CLIP", "Door belt tensioner clip set", "350", "11021DB", 18, False),
    ("HANGER_ROL", "Car door hanger roller set", "330", "11022HR", 160, False),
    ("LAND_ROL", "Landing door hanger roller set", "330", "11042LR", 140, False),
    ("INTERLOCK", "Landing door interlock", "210", "11041LI", 210, False),
    ("DOOR_PANEL", "Door panel stainless", "330", "11043DP", 520, False),
    ("BRK_ACT", "Brake actuator", "320", "10041BA", 640, False),
    ("BRK_SHIM", "Brake air-gap shim kit", "350", "10041BA", 15, False),
    ("BRK_LIN", "Brake lining set", "320", "10042BL", 1320, False),
    ("BRK_LIN_KIT", "Brake lining fixing kit", "350", "10042BL", 48, False),
    ("BRK_CLEAN", "Brake cleaner 1 L", "700", "10042BL", 32, False),
    ("BRK_MSW", "Brake monitoring switch", "210", "10043BM", 95, False),
    ("INV_FAN", "Inverter cooling fan", "340", "10051CF", 68, False),
    ("INV_FILTER", "Inverter filter mat", "340", "10051CF", 16, False),
    ("INV_PASTE", "Inverter thermal paste kit", "350", "10011IV", 22, False),
    ("THERM_BRD", "Heatsink thermistor board", "220", "10012TS", 520, True),
    ("THERM_SEAL", "Thermistor board connector seal", "350", "10012TS", 28, False),
    ("MOT_FAN_SW", "Motor fan thermal switch", "410", "10022MF", 230, False),
    ("MOT_SEAL", "Motor fan connector seal", "350", "10022MF", 6, False),
    ("MOT_FILTER", "Motor fan filter", "340", "10022MF", 145, False),
    ("POS_SENSOR", "Car position sensor", "210", "14011PS", 240, False),
    ("ROPES", "Hoist rope set", "420", "14021HR", 2900, False),
    ("ROPE_KIT", "Rope termination kit", "350", "14021HR", 65, False),
    ("CAB_FAN", "Cabinet cooling fan", "360", "12021CF", 85, False),
    ("CAB_FILTER", "Cabinet filter mat", "350", "12021CF", 9, False),
    ("SAFE_RELAY", "Safety relay", "210", "13011SR", 95, False),
    ("LOAD_DEV", "Load weighing device", "210", "14041LW", 160, False),
    ("BATT", "Emergency battery pack 12 V", "510", "12031UP", 260, False),
    ("COP_BOARD", "Car operating panel button board", "220", "15011CP", 520, True),
    ("GUIDE_LIN", "Guide shoe liner set", "420", "14031GS", 120, False),
    ("HALL_BTN", "Hall call button", "510", "15021HB", 75, False),
    ("LED_PANEL", "Car LED lighting panel", "610", "16011LP", 140, False),
    ("VENT_FAN", "Car ventilation fan", "610", "16021VF", 190, True),
    ("LUBE", "Guide rail lubricant 5 L", "700", "14031GS", 32, False),
    ("GOV_ROPE", "Governor rope", "420", "13021OG", 310, False),
    ("ENC_CABLE", "Motor encoder cable", "510", "10021TM", 110, False),
]
_used = set()
PART_NO = {}
for key, *_ in PARTS_DEF:
    while True:
        n = str(R.randint(47000000, 89999999))
        if n not in _used:
            _used.add(n)
            PART_NO[key] = n
            break
PART = {p[0]: p for p in PARTS_DEF}

# Failure modes (3-digit code used inside the failure code) -------------------------------------
FM = {
    "SW": ("410", "Firmware calibration issue", "Software"),
    "DRIFT": ("220", "Sensor signal drift", "Electrical"),
    "ELEC": ("210", "Electrical failure", "Electrical"),
    "CLOG": ("310", "Clogged or contaminated", "Contamination"),
    "DUST": ("310", "Dust and debris build-up", "Contamination"),
    "STUCK": ("520", "Stuck or seized", "Mechanical"),
    "WEAR": ("710", "Wear", "Mechanical"),
    "STRETCH": ("720", "Rope elongation", "Mechanical"),
    "MECH": ("510", "Mechanical failure", "Mechanical"),
    "ADJ": ("530", "Out of adjustment", "Mechanical"),
    "DAMAGE": ("610", "Impact damage", "Mechanical"),
}

# Repair solutions (normalised catalogue) ---------------------------------------------------------
# code: name, type, op suffix, component, main part key or None, main qty range, consequent parts,
#       standard hours, failure mode key, firmware version, available from, cause texts, correction texts
SOL = {
    "DOOR-FW31": ("Door operator firmware update to v3.1", "SOFTWARE_UPDATE", "21", "11011DO", None, (1, 1), [], 1.0, "SW", "3.1", date(2023, 1, 1),
                  ["Known firmware issue on door close-time monitoring, door operator firmware below recommended level.",
                   "Door close monitoring too strict with current door operator firmware."],
                  ["Updated door operator firmware to version 3.1, ran door learn cycle, test OK.",
                   "Reprogrammed door operator to firmware 3.1 per service information, 20 cycles OK."]),
    "DOOR-FW32": ("Door operator firmware update to v3.2", "SOFTWARE_UPDATE", "21", "11011DO", None, (1, 1), [], 1.0, "SW", "3.2", date(2025, 3, 1),
                  ["Door close-time calibration out of date, service bulletin recommends firmware 3.2.",
                   "Door operator firmware below 3.2, close-force profile known to cause false timeouts."],
                  ["Installed door operator firmware 3.2 as per bulletin, ran door learn cycle, 50 cycles OK.",
                   "Reprogrammed door operator to firmware 3.2, close-time test passed."]),
    "DOOR-LC": ("Replace light curtain", "PART_REPLACEMENT", "01", "11031LC", "LC_PAIR", (1, 1), [], 1.2, "DRIFT", "", date(2023, 1, 1),
                ["Light curtain beams intermittent, suspected sensor drift.",
                 "Light curtain signal not consistent, door reopening suspected from curtain."],
                ["Replaced light curtain pair, aligned beams, door cycles OK.",
                 "Replaced light curtain, test run OK."]),
    "DOOR-BELT": ("Replace door drive belt and pulleys", "PART_REPLACEMENT", "01", "11021DB", "DOOR_BELT", (1, 1), [("BELT_CLAMP", 1), ("BELT_CLIP", 1)], 2.5, "WEAR", "", date(2023, 1, 1),
                  ["Door drive belt worn and slipping, door close too slow.",
                   "Belt tension lost, pulley bearing noisy, door stalls before closing."],
                  ["Replaced door drive belt, pulleys and clamps, re-tensioned, door test OK.",
                   "New belt and pulley set fitted with clips, door learn cycle OK."]),
    "BRK-ADJ": ("Clean and adjust machine brake", "ADJUSTMENT", "05", "10041BA", None, (1, 1), [("BRK_SHIM", 1)], 2.0, "ADJ", "", date(2023, 1, 1),
                ["Brake air gap out of tolerance, brake dragging on release.",
                 "Brake sluggish because of dust on armature, air gap too small."],
                ["Cleaned brake, reset air gap with new shims, brake test OK.",
                 "Adjusted brake air gap, cleaned armature, test OK."]),
    "BRK-ACT": ("Replace brake actuator", "PART_REPLACEMENT", "01", "10041BA", "BRK_ACT", (1, 1), [("BRK_SHIM", 1)], 2.2, "STUCK", "", date(2023, 1, 1),
                ["Brake actuator not lifting fully, monitoring switch reports brake closed.",
                 "Brake magnet coil weak, release incomplete."],
                ["Replaced brake actuator and shims, adjusted air gap, brake test OK.",
                 "Fitted new brake actuator, release monitoring calibrated, test OK."]),
    "BRK-LIN": ("Replace brake linings", "PART_REPLACEMENT", "01", "10042BL", "BRK_LIN", (1, 1), [("BRK_LIN_KIT", 1), ("BRK_CLEAN", 2)], 4.5, "WEAR", "", date(2023, 1, 1),
                ["Suspected glazed brake linings causing release fault.",
                 "Brake linings worn, release not consistent."],
                ["Replaced brake linings with fixing kit, cleaned drum, brake test OK.",
                 "New lining set fitted, brake bedded in, test OK."]),
    "INV-FAN": ("Replace inverter cooling fan and filter", "PART_REPLACEMENT", "01", "10051CF", "INV_FAN", (1, 1), [("INV_FILTER", 1)], 0.8, "DUST", "", date(2023, 1, 1),
                ["Inverter cooling fan clogged with dust, poor air flow.",
                 "Heatsink air flow below specification, fan and filter blocked."],
                ["Replaced inverter cooling fan and filter mat, temperature test OK.",
                 "New fan and filter fitted, heatsink temperature back to normal."]),
    "INV-UNIT": ("Replace drive inverter", "PART_REPLACEMENT", "01", "10011IV", "INV", (1, 1), [("INV_PASTE", 1), ("INV_FAN", 1), ("INV_FILTER", 1)], 4.0, "WEAR", "", date(2023, 1, 1),
                 ["Inverter power stage degraded, heatsink overheating at rated load.",
                  "Inverter temperature rise test failed, power module worn."],
                 ["Replaced drive inverter with new fan and filter, load test OK.",
                  "Fitted new inverter, thermal paste renewed, load test OK."]),
    "INV-THS": ("Replace heatsink thermistor board", "PART_REPLACEMENT", "01", "10012TS", "THERM_BRD", (1, 1), [("THERM_SEAL", 1)], 1.5, "DRIFT", "", date(2023, 1, 1),
                ["Suspected heatsink thermistor reading too high.",
                 "Thermistor value outside limits at ambient temperature."],
                ["Replaced heatsink thermistor board and seal, test run OK.",
                 "Replaced thermistor board, test OK."]),
    "DRV-CLN": ("Clean motor and drive ventilation", "CLEANING", "05", "10022MF", None, (1, 1), [], 1.5, "DUST", "", date(2023, 1, 1),
                ["Motor ventilation blocked with dust and debris.",
                 "Machine space ventilation poor, motor fan intake blocked."],
                ["Cleaned motor fan and drive ventilation paths, test OK.",
                 "Ventilation cleaned with compressed air, temperature test OK."]),
    "DRV-FAN": ("Replace motor fan thermal switch", "PART_REPLACEMENT", "01", "10022MF", "MOT_FAN_SW", (1, 1), [("MOT_SEAL", 1), ("MOT_FILTER", 1)], 2.0, "STUCK", "", date(2023, 1, 1),
                ["Motor fan thermal switch stuck open, fan not starting.",
                 "Fan thermal switch found faulty, motor not cooled."],
                ["Replaced motor fan thermal switch and filter, test OK.",
                 "New thermal switch fitted, fan filter replaced, test OK."]),
    "LVL-CAL": ("Relearn floor positions with service tool", "ADJUSTMENT", "10", "14011PS", None, (1, 1), [], 1.0, "ADJ", "", date(2023, 1, 1),
                ["Floor table offset, car stops above or below landing.",
                 "Levelling accuracy out of tolerance after building settlement."],
                ["Performed floor-table relearn with service tool, levelling OK.",
                 "Relearned floor positions, levelling within 5 mm."]),
    "LVL-SNS": ("Replace car position sensor", "PART_REPLACEMENT", "01", "14011PS", "POS_SENSOR", (1, 1), [], 0.8, "DRIFT", "", date(2023, 1, 1),
                ["Car position sensor reading implausible.",
                 "Position sensor signal not consistent with encoder."],
                ["Replaced car position sensor, relearned floors, levelling OK.",
                 "New position sensor fitted, values plausible, test OK."]),
    "LVL-RPL": ("Replace hoist ropes", "PART_REPLACEMENT", "01", "14021HR", "ROPES", (1, 1), [("ROPE_KIT", 1)], 3.0, "STRETCH", "", date(2023, 1, 1),
                ["Suspected rope elongation causing levelling error.",
                 "Rope stretch beyond limit, car re-levels repeatedly."],
                ["Replaced hoist rope set and terminations, levelling OK.",
                 "Fitted new ropes with termination kit, test OK."]),
    # background repairs
    "BG-CABFAN": ("Replace controller cabinet fan", "PART_REPLACEMENT", "01", "12021CF", "CAB_FAN", (1, 1), [("CAB_FILTER", 1)], 1.0, "STUCK", "", date(2023, 1, 1),
                  ["Cabinet fan seized."], ["Replaced cabinet fan and filter mat, temperature OK."]),
    "BG-RELAY": ("Replace safety relay", "PART_REPLACEMENT", "01", "13011SR", "SAFE_RELAY", (1, 1), [], 0.7, "ELEC", "", date(2023, 1, 1),
                 ["Safety relay contacts worn, safety chain voltage drops."], ["Replaced safety relay, safety chain test OK."]),
    "BG-INTLK": ("Replace landing door interlock", "PART_REPLACEMENT", "01", "11041LI", "INTERLOCK", (1, 1), [], 1.2, "WEAR", "", date(2023, 1, 1),
                 ["Landing door interlock contact worn."], ["Replaced landing door interlock, adjusted, test OK."]),
    "BG-LOAD": ("Replace load weighing device", "PART_REPLACEMENT", "01", "14041LW", "LOAD_DEV", (1, 1), [], 0.8, "DRIFT", "", date(2023, 1, 1),
                ["Load weighing signal intermittent."], ["Replaced load weighing device, calibrated, OK."]),
    "BG-BATT": ("Replace emergency battery", "PART_REPLACEMENT", "01", "12031UP", "BATT", (1, 1), [], 0.4, "ELEC", "", date(2023, 1, 1),
                ["Emergency battery does not hold charge."], ["Replaced emergency battery, rescue operation test OK."]),
    "BG-COP": ("Replace car operating panel board", "PART_REPLACEMENT", "01", "15011CP", "COP_BOARD", (1, 1), [], 1.0, "ELEC", "", date(2023, 1, 1),
               ["Button board input shorted, button stuck."], ["Replaced car panel button board, all calls OK."]),
    "BG-GUIDE": ("Replace guide shoe liners", "PART_REPLACEMENT", "01", "14031GS", "GUIDE_LIN", (1, 2), [("LUBE", 1)], 1.5, "WEAR", "", date(2023, 1, 1),
                 ["Guide shoe liners worn, car vibrating."], ["Replaced guide shoe liners, lubricated rails, ride OK."]),
    "BG-HALL": ("Replace hall call button", "PART_REPLACEMENT", "01", "15021HB", "HALL_BTN", (1, 2), [], 0.5, "ELEC", "", date(2023, 1, 1),
                ["Hall call button not registering."], ["Replaced hall call button, call registered OK."]),
    "BG-VENT": ("Replace car ventilation fan", "PART_REPLACEMENT", "01", "16021VF", "VENT_FAN", (1, 1), [], 1.0, "MECH", "", date(2023, 1, 1),
                ["Car fan bearing seized."], ["Replaced car ventilation fan, airflow OK."]),
    "BG-LIGHT": ("Replace car LED lighting panel", "PART_REPLACEMENT", "01", "16011LP", "LED_PANEL", (1, 2), [], 0.4, "ELEC", "", date(2023, 1, 1),
                 ["LED panel driver failure."], ["Replaced LED lighting panel, OK."]),
    "BG-PANEL": ("Replace damaged door panel", "PART_REPLACEMENT", "01", "11043DP", "DOOR_PANEL", (1, 1), [], 2.0, "DAMAGE", "", date(2023, 1, 1),
                 ["Door panel dented by impact."], ["Replaced door panel, door adjusted, test OK."]),
    "BG-ROLL": ("Replace landing door hanger rollers", "PART_REPLACEMENT", "01", "11042LR", "LAND_ROL", (1, 1), [], 1.8, "WEAR", "", date(2023, 1, 1),
                ["Landing door rollers worn, door noisy."], ["Replaced landing door hanger rollers, door smooth."]),
}


def op_code(sol):
    return SOL[sol][3] + SOL[sol][2]           # 7-char component + 2-digit operation = 9 chars


def sol_main_part_for_causal(sol):
    s = SOL[sol]
    if s[4]:
        return s[4]
    return {"11011DO": "DO_CTRL", "10041BA": "BRK_ACT", "10022MF": "MOT_FAN_SW", "14011PS": "POS_SENSOR"}[s[3]]


def indicative_cost(sol):
    s = SOL[sol]
    c = s[7] * 85
    if s[4]:
        c += PART[s[4]][4] * s[5][0]
    c += sum(PART[k][4] * q for k, q in s[6])
    return round(c)


# Background ticket types: solution, related fault code (or None), weight, success probability, complaint
BG_TYPES = [
    ("BG-CABFAN", "4110-0", 6, 0.95, ["Elevator out of service, cabinet over-temperature, fault {fc}.", "Lift stopped at floor, code {fc} on controller."]),
    ("BG-RELAY", "1305-1", 4, 0.93, ["Lift stops randomly between floors, safety chain fault {fc}.", "Out of service, code {fc} logged."]),
    ("BG-INTLK", "2130-7", 3, 0.90, ["Lift will not leave floor 3, landing door lock fault {fc}.", "Landing door not locking, code {fc}."]),
    ("BG-LOAD", "5201-2", 5, 0.92, ["Overload buzzer with empty car, fault {fc}.", "Car refuses calls, load weighing code {fc}."]),
    ("BG-BATT", "1610-18", 6, 0.95, ["Emergency light test failed, fault {fc}.", "Rescue battery warning, code {fc}."]),
    ("BG-COP", "5310-3", 3, 0.90, ["Car keeps going to the same floor, button input fault {fc}.", "Button stuck lit in car, code {fc}."]),
    ("BG-GUIDE", None, 10, 0.97, ["Car vibrates and is noisy during travel.", "Passengers report shaking ride."]),
    ("BG-HALL", None, 5, 0.95, ["Hall button on ground floor not working.", "Landing call not registered."]),
    ("BG-VENT", None, 5, 0.96, ["Car fan not working, car stuffy.", "Ventilation fan noisy."]),
    ("BG-LIGHT", None, 6, 0.98, ["Car light not working.", "Car lighting flickering."]),
    ("BG-PANEL", None, 4, 0.96, ["Door panel dented.", "Landing door panel damaged by trolley."]),
    ("BG-ROLL", None, 4, 0.95, ["Landing door very noisy when opening.", "Landing door rumbles."]),
]
BG_SYMPTOM = {"BG-CABFAN": "Cabinet over-temperature", "BG-RELAY": "Random stops", "BG-INTLK": "Lift will not leave floor",
              "BG-LOAD": "False overload", "BG-BATT": "Emergency battery low", "BG-COP": "Car button stuck",
              "BG-GUIDE": "Noisy ride", "BG-HALL": "Landing call not registered", "BG-VENT": "Car fan failure",
              "BG-LIGHT": "Car light failure", "BG-PANEL": "Door panel damaged", "BG-ROLL": "Noisy landing door"}

# Demo stories ---------------------------------------------------------------------------------
STORIES = [
    dict(id="S1", fault="2104-7", title="Door close timeout on C40 MRL elevators",
         tech={"510063001": 36, "510080001": 8, "520063001": 7, "520100001": 5}, win=(date(2023, 4, 1), date(2026, 5, 31)),
         first={"DOOR-FW31": 0.38, "DOOR-LC": 0.30, "DOOR-FW32": 0.22, "DOOR-BELT": 0.10},
         first_after={"DOOR-FW32": 0.55, "DOOR-FW31": 0.10, "DOOR-LC": 0.25, "DOOR-BELT": 0.10},
         success={"DOOR-FW31": 0.20, "DOOR-FW32": 0.88, "DOOR-LC": 0.25, "DOOR-BELT": 0.78},
         nxt={"DOOR-FW32": 3, "DOOR-BELT": 2, "DOOR-LC": 1.5, "DOOR-FW31": 0.4}, wrong={"DOOR-LC"}, max_attempts=3,
         symptom="Elevator out of service, door does not close", protagonist="510063001",
         complaint=["Building manager reports lift out of service, door keeps trying to close, fault {fc} active.",
                    "Lift stuck at lobby with doors open. Controller shows door fault {fc}.",
                    "Tenants report doors closing very slowly then lift stops. Code {fc} logged."]),
    dict(id="S2", fault="3305-7", title="Machine brake not releasing on C20 geared elevators",
         tech={"510045001": 30, "520045001": 14}, win=(date(2023, 3, 1), date(2026, 5, 31)), co_fault=("3306-17", 0.65),
         first={"BRK-ADJ": 0.55, "BRK-ACT": 0.35, "BRK-LIN": 0.10}, success={"BRK-ADJ": 0.30, "BRK-ACT": 0.90, "BRK-LIN": 0.35},
         nxt={"BRK-ACT": 3, "BRK-LIN": 1, "BRK-ADJ": 0.3}, wrong={"BRK-LIN"}, max_attempts=3,
         symptom="Lift does not start, brake fault", protagonist="510045001",
         complaint=["Lift does not start from floor, brake fault {fc} on controller.",
                    "Car jerks and stops, code {fc} active.",
                    "Out of service after brake noise. Fault {fc}."]),
    dict(id="S3", fault="4201-0", title="Inverter overheating on C60 high-rise elevators",
         tech={"510160001": 22, "520200001": 16}, win=(date(2023, 5, 1), date(2026, 5, 31)),
         first={"INV-FAN": 0.50, "INV-THS": 0.30, "INV-UNIT": 0.20}, success={"INV-FAN": 0.68, "INV-UNIT": 0.93, "INV-THS": 0.25},
         nxt={"INV-UNIT": 3, "INV-FAN": 1.5, "INV-THS": 0.5}, wrong={"INV-THS"}, max_attempts=3,
         symptom="Lift stops in peak hours, drive overheating", protagonist="510160001",
         complaint=["Lift stops during morning peak, drive over-temperature {fc}.",
                    "Car slows down then stops, code {fc} stored.",
                    "Elevator out of service in the afternoon. Fault {fc} active."]),
    dict(id="S4", fault="4105-0", title="Traction motor overheating (few cases)",
         tech={"510080001": 3, "520100001": 2}, win=(date(2024, 1, 1), date(2026, 4, 30)),
         first={"DRV-CLN": 0.5, "DRV-FAN": 0.5}, success={"DRV-CLN": 0.5, "DRV-FAN": 0.7},
         nxt={"DRV-FAN": 2, "DRV-CLN": 1}, wrong=set(), max_attempts=2,
         script=[[("DRV-CLN", False), ("DRV-FAN", True)], [("DRV-FAN", True)], [("DRV-CLN", True)],
                 [("DRV-FAN", False)], [("DRV-CLN", False), ("DRV-FAN", True)]],
         symptom="Motor overheating", protagonist="510080001",
         complaint=["Motor temperature alarm during heavy traffic. Fault {fc}.",
                    "Lift out of service, motor overheating, code {fc}."]),
    dict(id="S5", fault="1520-2", title="Levelling error on Stratlift elevators",
         tech={"520063001": 18, "520100001": 10, "520200001": 8}, win=(date(2023, 6, 1), date(2026, 5, 31)),
         first={"LVL-CAL": 0.55, "LVL-SNS": 0.25, "LVL-RPL": 0.20}, success={"LVL-CAL": 0.45, "LVL-SNS": 0.85, "LVL-RPL": 0.80},
         nxt={"LVL-SNS": 3, "LVL-RPL": 1.5, "LVL-CAL": 0.3}, wrong={"LVL-RPL"}, max_attempts=3,
         symptom="Car stops out of level, trip hazard", protagonist="520063001",
         complaint=["Car stops 3 cm below landing, trip hazard. Fault {fc} active.",
                    "Levelling error reported by residents, code {fc}."]),
]
STORY_FAULTS = {s["fault"] for s in STORIES}

# OEM error code cross-reference (main controller, door operator and drive codes, per controller platform)
OEM_FIXED = {("C60", "4201-0"): "6231", ("C60", "1520-2"): "6418", ("C40", "2104-7"): "3104", ("C40", "1520-2"): "3418",
             ("C20", "3305-7"): "2305", ("C60", "2104-7"): "6104"}
OEM = {}
_oem_used = defaultdict(set)
for (pf, fc), v in OEM_FIXED.items():
    OEM[(pf, fc)] = v
    _oem_used[pf].add(v)
for pf in PLATFORMS:
    base = {"C20": 2000, "C40": 3000, "C60": 6000}[pf]
    for fc, f in FAULTS.items():
        if f[5] not in (0, 1, 2) or (pf, fc) in OEM:
            continue
        while True:
            v = str(base + R.randint(100, 999))
            if v not in _oem_used[pf]:
                _oem_used[pf].add(v)
                OEM[(pf, fc)] = v
                break
OEM_HEX = {k: format(R.randint(0x1000, 0xFFFF), "04X") for k in OEM}


def oem_display(platform, fc):
    """On C60 controllers the service tool shows proprietary codes for main controller and drive modules."""
    return platform == "C60" and FAULTS[fc][5] in (0, 2)


def fc_text(fc, platform, style=None):
    """How a fault code is written by a field technician in free text."""
    f = FAULTS[fc]
    if oem_display(platform, fc):
        return f"error {OEM[(platform, fc)]}"
    style = style if style is not None else R.randint(0, 2)
    return [f"LMS {f[0]} mode {f[1]}", f"{f[0]}-{f[1]}", f"{f[0]}/{f[1]}"][style]


# ------------------------------------------------------------------------------------------------
# 2. Service branches and installed units
# ------------------------------------------------------------------------------------------------
COUNTRIES = ["IT", "IT", "FR", "FR", "DE", "DE", "ES", "PL", "GB"]
BRANCHES = []
_bc = set()
for i in range(24):
    while True:
        code = str(R.randint(110000, 389999))
        if code not in _bc:
            _bc.add(code)
            break
    BRANCHES.append((code, COUNTRIES[i % len(COUNTRIES)]))
BRANCH_COUNTRY = dict(BRANCHES)
TOOL_OF_BRANCH = {d: f"ST{R.randint(100000, 999999)}" for d, _ in BRANCHES}
BUILDING = {"MRL_GEARLESS": {"RESIDENTIAL": 6, "OFFICE": 3, "RETAIL": 1},
            "GEARLESS_TRACTION": {"OFFICE": 5, "HOSPITAL": 3, "HOTEL": 2},
            "GEARED_TRACTION": {"RESIDENTIAL": 7, "OFFICE": 2, "SCHOOL": 1}}

YEAR_LETTER = {2021: "M", 2022: "N", 2023: "P", 2024: "R", 2025: "S", 2026: "T"}
units = []
_serials, _ucodes, _ctl = set(), set(), set()
for cf in CONFIGS:
    code, series, model_code, model_name, pf, load, speed, drive, door, vdig, n = cf
    brand, _, prefix, sl = SERIES[series]
    for _ in range(n):
        build = rdate(date(2021, 6, 1), date(2025, 9, 30))
        install = build + timedelta(days=R.randint(30, 150))
        full = R.random() < 0.35
        w_end = date(install.year + (5 if full else 3), install.month, min(install.day, 28)) - timedelta(days=1)
        while True:
            s = R.randint(10000, 99999)
            if s not in _serials:
                _serials.add(s)
                break
        plant = R.choice("AB")
        eq = f"{prefix}{sl}{vdig}{'G' if 'GEARLESS' in drive else 'T'}L{plant}{YEAR_LETTER[build.year]}{s:05d}"
        tag = eq[3] + eq[9:]
        while True:
            u = str(R.randint(3000000000, 3999999999))
            if u not in _ucodes:
                _ucodes.add(u)
                break
        while True:
            e = f"K{pf[1:]}{R.randint(1000000, 9999999)}"
            if e not in _ctl:
                _ctl.add(e)
                break
        branch, country = R.choice(BRANCHES)
        connected = R.random() < 0.85
        units.append(dict(unit=u, eq=eq, tag=tag, ctl_sn=e, cfg=code, platform=pf, build=build, install=install,
                          w_start=install, w_end=w_end, full=full, country=country, branch=branch, connected=connected,
                          building=wchoice(BUILDING[drive]),
                          gateway=f"GW{R.randint(1000000, 9999999)}" if connected else "",
                          rate=R.uniform(40000, 160000), sw_events=[], stories=set()))


def trips_at(m, d):
    return int(max(0, (d - m["install"]).days) / 365.0 * m["rate"] + 50)


def sw_at(m, d, sa):
    v = PLATFORMS[m["platform"]]["sw"][sa]
    for ed, esa, ver in sorted(m["sw_events"]):
        if esa == sa and ed < d:
            v = ver
    return v


# ------------------------------------------------------------------------------------------------
# 3. Event generation: story episodes, background tickets, monitoring events, service-tool sessions
# ------------------------------------------------------------------------------------------------
mon = {}                  # (equipment_id, date, fault) -> dict
tickets = []              # dicts, numbered later
sessions = []             # (unit, datetime, branch, list of (fault, status), purpose)
protected = defaultdict(list)   # (equipment_id, fault) -> intervals where no background noise is allowed


def add_mon(m, d, fc, occ=None):
    if not m["connected"] or d < max(MON_START, m["install"]) or d > CUTOFF:
        return
    key = (m["eq"], d, fc)
    occ = occ if occ is not None else R.randint(1, 45)
    h1 = R.randint(6, 12)
    h2 = min(23, h1 + R.randint(0, 10))
    f = FAULTS[fc]
    if key in mon:
        mon[key]["occ"] += occ
    else:
        first = datetime(d.year, d.month, d.day, h1, R.randint(0, 59), R.randint(0, 59))
        last = first + timedelta(hours=h2 - h1, minutes=R.randint(0, 59), seconds=R.randint(0, 59))
        last = min(last, datetime(d.year, d.month, d.day, 23, 59, 59))
        mon[key] = dict(m=m, d=d, fc=fc, occ=occ, first=first, last=last,
                        oos=f[7] == "A", alarm=f[7] in ("A", "B"))


def fault_days(m, start, end, fc, n_min, n_max):
    days = sorted({rdate(start, end) for _ in range(R.randint(n_min, n_max))})
    for d in days:
        add_mon(m, d, fc)
    return days


def other_branch_same_country(m):
    same = [d for d, c in BRANCHES if c == m["country"] and d != m["branch"]]
    return R.choice(same) if same and R.random() < 0.1 else m["branch"]


def new_ticket(m, story, sol, failure, attempt, prev=None, fc=None, complaint=None):
    repair = failure + timedelta(days=R.randint(0, 6))
    tdate = repair + timedelta(days=R.randint(1, 10))
    c = dict(m=m, story=story, sol=sol, failure=failure, repair=repair, ticket_date=tdate,
             approval=tdate + timedelta(days=R.randint(10, 40)), attempt=attempt, prev=prev, fault=fc,
             branch=other_branch_same_country(m), complaint=complaint, effective=None)
    tickets.append(c)
    return c


# 3a. story episodes
story_counter = Counter()
FW_FIRST_AVAILABLE = SOL["DOOR-FW32"][10]
for st in STORIES:
    fc = st["fault"]
    for cfc, n in st["tech"].items():
        pool = [m for m in units if m["cfg"] == cfc and not m["stories"]]
        pool += [m for m in units if m["cfg"] == cfc and m["stories"] and st["id"] not in m["stories"]]
        chosen = 0
        for m in pool:
            if chosen >= n:
                break
            lo = max(st["win"][0], m["install"] + timedelta(days=60))
            hi = min(st["win"][1], m["w_end"] - timedelta(days=200))
            if (hi - lo).days < 30:
                continue
            if st["id"] in ("S1", "S3", "S5") and not m["connected"] and R.random() < 0.6:
                continue    # most story units are connected, a few are not
            chosen += 1
            m["stories"].add(st["id"])
            failure = rdate(lo, hi)
            tried = []
            prev = None
            script = st["script"][story_counter[st["id"]]] if "script" in st else None
            story_counter[st["id"]] += 1
            for attempt in range(1, st["max_attempts"] + 1):
                if script is not None:
                    if attempt > len(script):
                        break
                    sol, scripted_ok = script[attempt - 1]
                else:
                    weights = (st["first_after"] if attempt == 1 and "first_after" in st and failure >= FW_FIRST_AVAILABLE
                               else st["first"] if attempt == 1 else st["nxt"])
                    avail = {k: w for k, w in weights.items() if k not in tried and SOL[k][10] <= failure}
                    if not avail:
                        break
                    sol = wchoice(avail)
                tried.append(sol)
                onset = failure - timedelta(days=R.randint(2, 21))
                if prev is not None:
                    onset = max(onset, prev["repair"] + timedelta(days=1))
                fault_days(m, onset, failure, fc, 3, 9)
                if st.get("co_fault") and R.random() < st["co_fault"][1]:
                    fault_days(m, onset, failure, st["co_fault"][0], 1, 4)
                complaint = None
                if prev is not None:
                    weeks = max(1, (failure - prev["repair"]).days // 7)
                    complaint = f"Fault {{fc}} returned {weeks} weeks after previous visit. " + R.choice(st["complaint"]).split(". ")[0].rstrip(".") + "."
                c = new_ticket(m, st["id"], sol, failure, attempt, prev, fc, complaint)
                if SOL[sol][1] == "SOFTWARE_UPDATE":
                    m["sw_events"].append((c["repair"], 1, SOL[sol][9]))
                ok = scripted_ok if script is not None else R.random() < st["success"][sol]
                c["effective"] = ok
                fu_end = c["repair"] + timedelta(days=FOLLOW_UP_DAYS)
                if ok:
                    protected[(m["eq"], fc)].append((c["repair"], CUTOFF))
                    break
                rec = c["repair"] + timedelta(days=R.randint(8, 55))
                nxt_fail = rec + timedelta(days=R.randint(1, 10))
                last = attempt == st["max_attempts"] or (script is not None and attempt == len(script))
                go_on = not last and nxt_fail <= min(fu_end, m["w_end"], date(2026, 9, 1)) and (script is not None or R.random() <= 0.85)
                if go_on:
                    fault_days(m, rec, nxt_fail - timedelta(days=1), fc, 1, 4)   # recurrence, before the next attempt
                else:
                    fault_days(m, rec, rec + timedelta(days=R.randint(3, 14)), fc, 2, 7)
                    protected[(m["eq"], fc)].append((c["repair"], CUTOFF))
                    break
                prev = c
                failure = nxt_fail

# 3b. protagonist units: an open case right now (monitoring + service-tool session, no ticket yet)
protagonists = {}
for st in STORIES:
    cand = [m for m in units if m["cfg"] == st["protagonist"] and not m["stories"] and m["connected"]
            and m["w_end"] > CUTOFF + timedelta(days=60)]
    m = cand[0]
    m["stories"].add(st["id"] + "-open")
    onset = CUTOFF - timedelta(days=R.randint(12, 18))
    fault_days(m, onset, CUTOFF - timedelta(days=2), st["fault"], 4, 7)
    add_mon(m, onset, st["fault"])
    if st.get("co_fault"):
        fault_days(m, onset, CUTOFF - timedelta(days=2), st["co_fault"][0], 1, 3)
    protected[(m["eq"], st["fault"])].append((MON_START, CUTOFF))
    sdt = datetime(2026, 11, 28, 9, R.randint(0, 59), 0)
    sessions.append((m, sdt, m["branch"], [(st["fault"], "ACTIVE")], "open case"))
    protagonists[st["id"]] = m

# 3c. background tickets
for m in units:
    lo = max(MON_START, m["install"] + timedelta(days=30))
    hi = min(m["w_end"], CUTOFF - timedelta(days=12))
    if hi <= lo:
        continue
    n = R.choices([0, 1, 2, 3], weights=[40, 35, 18, 7])[0]
    for _ in range(n):
        bg = R.choices(BG_TYPES, weights=[b[2] for b in BG_TYPES])[0]
        sol, fc, _, p_ok, compl = bg
        failure = rdate(lo, hi)
        if fc:
            fault_days(m, failure - timedelta(days=R.randint(1, 10)), failure, fc, 1, 4)
        c = new_ticket(m, None, sol, failure, 1, None, fc, R.choice(compl))
        c["effective"] = R.random() < p_ok
        if fc:
            if c["effective"]:
                protected[(m["eq"], fc)].append((c["repair"], c["repair"] + timedelta(days=FOLLOW_UP_DAYS)))
            else:
                rec = c["repair"] + timedelta(days=R.randint(10, 60))
                if rec < CUTOFF:
                    fault_days(m, rec, min(CUTOFF, rec + timedelta(days=7)), fc, 1, 3)

# 3d. background monitoring noise (never story fault codes; never inside protected intervals)
NOISE = [("2120-31", 75), ("1610-18", 180), ("2111-2", 300), ("3306-17", 420), ("4110-0", 700), ("5201-2", 400),
         ("4202-31", 500), ("2130-7", 900), ("1305-1", 1500), ("5310-3", 900)]
for m in units:
    if not m["connected"]:
        continue
    start = max(MON_START, m["install"])
    span = (CUTOFF - start).days
    if span <= 0:
        continue
    for fc, every in NOISE:
        k = max(0, round(span / every * R.uniform(0.4, 1.6)))
        for _ in range(k):
            d = rdate(start, CUTOFF)
            if any(a <= d <= b for a, b in protected.get((m["eq"], fc), [])):
                continue
            for j in range(R.randint(1, 2)):
                add_mon(m, d + timedelta(days=j), fc, occ=R.randint(1, 12))

# 3e. service-tool sessions (one per ticket at the repair, plus some routine maintenance visits)
for c in tickets:
    m = c["m"]
    faults = []
    if c["fault"]:
        faults.append((c["fault"], "ACTIVE"))
    hist = [k[2] for k in mon if k[0] == m["eq"] and c["repair"] - timedelta(days=120) <= k[1] < c["repair"] and k[2] != c["fault"]]
    for fc in sorted(set(hist))[:2]:
        faults.append((fc, "STORED"))
    if not faults:
        continue
    sdt = datetime(c["repair"].year, c["repair"].month, c["repair"].day, R.randint(7, 15), R.randint(0, 59), R.randint(0, 59))
    sessions.append((m, sdt, c["branch"], faults, "repair"))
for m in units:
    if R.random() < 0.3:
        d = rdate(max(MON_START, m["install"] + timedelta(days=200)), CUTOFF - timedelta(days=5))
        hist = sorted({k[2] for k in mon if k[0] == m["eq"] and d - timedelta(days=120) <= k[1] < d and k[2] not in STORY_FAULTS})
        if hist:
            sessions.append((m, datetime(d.year, d.month, d.day, R.randint(7, 15), R.randint(0, 59), 0), m["branch"],
                             [(fc, "STORED") for fc in hist[:3]], "maintenance"))

# ------------------------------------------------------------------------------------------------
# 4. Assemble tables
# ------------------------------------------------------------------------------------------------
tickets.sort(key=lambda c: (c["ticket_date"], c["m"]["unit"]))
tn = 770000000000
for c in tickets:
    tn += R.randint(7, 60)
    c["no"] = str(tn)


def fail_code(sol, comp=None):
    comp = comp or SOL[sol][3]
    return f"{system_of(comp)}0{comp}{FM[SOL[sol][8]][0]}1"


rows = defaultdict(list)

# 01 product catalog
for t in CONFIGS:
    code, series, model_code, model_name, pf, load, speed, drive, door, _, _ = t
    brand = SERIES[series][0]
    rows["01_prd_product_catalog"].append(dict(
        brand_code=brand, brand_name=BRANDS[brand], series_code=series, series_name=SERIES[series][1],
        model_code=model_code, model_name=model_name, config_code=code,
        config_description=f"{model_name} {load} kg {speed} m/s {drive.replace('_', ' ').lower()}, {door.replace('_', ' ').lower()} doors",
        controller_platform=pf, controller_platform_description=PLATFORMS[pf]["desc"],
        rated_load_kg=load, rated_speed_mps=speed, drive_type=drive, door_type=door))

# 02 unit registry
for m in units:
    rows["02_prd_unit_registry"].append(dict(
        unit_code=m["unit"], equipment_id=m["eq"], unit_tag=m["tag"], controller_serial_number=m["ctl_sn"], config_code=m["cfg"],
        manufacturing_date=m["build"], installation_date=m["install"], warranty_start_date=m["w_start"], warranty_end_date=m["w_end"],
        full_maintenance_contract=str(m["full"]).lower(), country_code=m["country"], building_type=m["building"],
        installing_branch_code=m["branch"], remote_monitoring_enabled=str(m["connected"]).lower(), gateway_serial=m["gateway"]))

# 03 component tree
for code, name, level, parent in COMPONENTS:
    rows["03_ref_component_tree"].append(dict(component_code=code, component_name=name, component_level=level,
                                               parent_component_code=parent))

# 04 fault code dictionary
for fc, f in FAULTS.items():
    rows["04_ref_fault_code_dictionary"].append(dict(
        fault_code=fc, signal_id=f[0], mode_id=f[1], signal_description=f[2], mode_description=MODE_DESC[f[1]],
        fault_description=f[3], component_code=f[4], system_code=system_of(f[4]), module_address=f[5],
        module_name=MODULES[f[5]], severity=f[6], alarm_class=f[7], causes_shutdown=str(f[8]).lower()))
    rows["04b_ref_fault_code_service_tool_format"].append(dict(fault_code=fc, service_tool_code=f"{f[0]}.{f[1]}"))

# 05 remote-monitoring fault days
for i, (k, t) in enumerate(sorted(mon.items(), key=lambda kv: (kv[1]["d"], kv[0][0], kv[0][2]))):
    f = FAULTS[t["fc"]]
    rows["05_mon_fault_days"].append(dict(
        record_id=f"RM{i + 1:07d}", equipment_id=t["m"]["eq"], gateway_serial=t["m"]["gateway"], event_date=t["d"],
        signal_id=f[0], mode_id=f[1], fault_code=t["fc"], module_address=f[5], occurrences=t["occ"],
        first_seen=t["first"].isoformat(), last_seen=t["last"].isoformat(), out_of_service=str(t["oos"]).lower(),
        degraded_alarm=str(t["alarm"]).lower(), trip_count=trips_at(t["m"], t["d"])))

# 06 OEM error code cross-reference
for (pf, fc), oem in sorted(OEM.items()):
    hx = OEM_HEX[(pf, fc)]
    rows["06_ref_oem_code_crossref"].append(dict(controller_platform=pf, oem_error_code=oem, supplier_code_hex=hx,
                                                  supplier_code_decimal=int(hx, 16), fault_code=fc,
                                                  failure_description=FAULTS[fc][3]))

# 07 service-tool fault readings
sessions.sort(key=lambda s: s[1])
for m, sdt, branch, faults, purpose in sessions:
    tool = TOOL_OF_BRANCH[branch]
    sid = f"{tool}_{sdt:%Y%m%d}_{sdt:%H%M%S}"
    for fc, status in faults:
        f = FAULTS[fc]
        raw = OEM[(m["platform"], fc)] if oem_display(m["platform"], fc) else f"{f[0]}.{f[1]}"
        ver = sw_at(m, sdt.date(), f[5]) if f[5] in (0, 1, 2) else "6.4"
        rows["07_svc_tool_fault_readings"].append(dict(
            session_id=sid, session_file_name=f"{sid}_LST_V7.zip", tool_serial=tool, branch_code=branch,
            unit_tag_entered=m["tag"], session_timestamp=sdt.isoformat(), trip_count=trips_at(m, sdt.date()),
            controller_module=MODULES[f[5]], module_sw_version=ver, fault_code_raw=raw, fault_status=status,
            occurrences=R.randint(1, 80), fault_description=f[3]))

# 08 part master
for key, desc, fam, comp, price, refurb in PARTS_DEF:
    rows["08_prt_part_master"].append(dict(part_number=PART_NO[key], part_description=desc, part_family_code=fam,
                                            part_family_name=FAMILIES[fam], component_code=comp, unit_price_eur=price,
                                            refurbished_available=str(refurb).lower()))
    if refurb:
        rows["08b_prt_refurbished_part_numbers"].append(dict(part_number=PART_NO[key],
                                                             refurbished_part_number=PART_NO[key] + "R"))

# 09 repair solution catalog
for code, s in SOL.items():
    rows["09_ref_repair_solution_catalog"].append(dict(
        solution_code=code, solution_name=s[0], solution_type=s[1], operation_code=op_code(code),
        component_code=s[3], main_part_number=PART_NO[s[4]] if s[4] else "", firmware_version=s[9],
        standard_labour_hours=s[7], indicative_cost_eur=indicative_cost(code), available_from=s[10]))

# 10-13 tickets, positions, AI extraction, part returns
returns = []
for c in tickets:
    m, sol = c["m"], c["sol"]
    s = SOL[sol]
    rate = LABOUR_RATE[BRANCH_COUNTRY[c["branch"]]]
    st = next((x for x in STORIES if x["id"] == c["story"]), None)
    fctxt = fc_text(c["fault"], m["platform"]) if c["fault"] else ""
    if c["complaint"]:
        complaint = c["complaint"].replace("{fc}", fctxt)
    else:
        complaint = R.choice(st["complaint"]).replace("{fc}", fctxt)
    cause = R.choice(s[11])
    correction = R.choice(s[12])
    fcode = fail_code(sol)
    causal = PART_NO[sol_main_part_for_causal(sol)]
    pos = []
    hrs = round(s[7] * R.uniform(0.85, 1.35), 1)
    pos.append(dict(position_type="LABOUR", part_number="", operation_code=op_code(sol), quantity=1, labour_hours=hrs,
                    amount_eur=round(hrs * rate, 2)))
    if s[4]:
        q = R.randint(*s[5])
        pn = PART_NO[s[4]]
        price = PART[s[4]][4]
        if PART[s[4]][5] and R.random() < 0.3:
            pn += "R"                     # refurbished version of the part
            price = round(price * 0.7)
        pos.append(dict(position_type="PART", part_number=pn, operation_code="", quantity=q, labour_hours="",
                        amount_eur=round(price * q, 2)))
    for k, q in s[6]:
        pos.append(dict(position_type="PART", part_number=PART_NO[k], operation_code="", quantity=q, labour_hours="",
                        amount_eur=round(PART[k][4] * q, 2)))
    if R.random() < 0.2:
        km = R.randint(10, 90)
        pos.append(dict(position_type="TRAVEL", part_number="", operation_code="", quantity=km, labour_hours="",
                        amount_eur=round(km * 0.9, 2)))
    total = round(sum(p["amount_eur"] for p in pos), 2)
    labour = round(sum(p["amount_eur"] for p in pos if p["position_type"] == "LABOUR"), 2)
    parts = round(sum(p["amount_eur"] for p in pos if p["position_type"] == "PART"), 2)
    for i, p in enumerate(pos, start=1):
        rows["11_fsm_ticket_position"].append(dict(ticket_number=c["no"], position_number=i * 10, failure_code=fcode,
                                                    component_defect_code=s[3], causal_part_number=causal, **p))
    entrapment = bool(c["fault"]) and FAULTS[c["fault"]][7] == "A" and R.random() < 0.12
    rows["10_fsm_ticket_header"].append(dict(
        ticket_number=c["no"], unit_code=m["unit"], unit_tag=m["tag"], config_code=m["cfg"],
        ticket_type_code="CM01" if c["failure"] > m["w_start"] + timedelta(days=3 * 365) else "CW01",
        ticket_status_code="C100", ticket_status_description="Closed", service_branch_code=c["branch"],
        service_branch_country=BRANCH_COUNTRY[c["branch"]], failure_date=c["failure"], repair_date=c["repair"],
        ticket_date=c["ticket_date"], approval_date=min(c["approval"], CUTOFF), trip_count_at_failure=trips_at(m, c["failure"]),
        passenger_entrapment=str(entrapment).lower(), complaint=complaint, cause=cause, correction=correction,
        labour_amount_eur=labour, parts_amount_eur=parts, total_amount_eur=total,
        follow_up_end_date=c["repair"] + timedelta(days=FOLLOW_UP_DAYS)))
    rows["10b_fsm_ticket_monitoring_window"].append(dict(ticket_number=c["no"],
                                                         monitoring_check_from_date=c["failure"] - timedelta(days=30)))
    # AI extraction from the free text
    oem_text = fctxt.startswith("error ")
    fm = FM[s[8]]
    rows["12_ai_ticket_text_extraction"].append(dict(
        ticket_number=c["no"], failure_code=fcode,
        fault_code=c["fault"] if c["fault"] and not oem_text else "",
        oem_error_code=fctxt.replace("error ", "") if oem_text else "",
        symptom=st["symptom"] if st else BG_SYMPTOM[sol], failure_mode=fm[1], failure_mode_category=fm[2],
        repair_solution_code=sol, causal_part_number=causal, system_name=COMP[system_of(s[3])][1],
        extraction_confidence=round(R.uniform(0.78, 0.98), 2)))
    # returned part analysis
    if s[1] == "PART_REPLACEMENT" and s[4] and R.random() < 0.6:
        received = c["repair"] + timedelta(days=R.randint(7, 20))
        analysed = received + timedelta(days=R.randint(5, 30))
        if analysed > CUTOFF:
            continue
        wrong = st is not None and sol in st["wrong"]
        if c["effective"]:
            nff = R.random() < 0.08
        else:
            nff = R.random() < (0.85 if wrong else 0.35)
        finding = ("No fault found: part tested within specification." if nff else
                   R.choice(["Defect confirmed on bench test.", "Internal failure confirmed, root cause wear.",
                             "Defect confirmed, dust contamination found inside part."]))
        returns.append(dict(ticket_number=c["no"], part_number=pos[1]["part_number"], received_date=received,
                            analysis_date=analysed, verdict="NO_FAULT_FOUND" if nff else "FAULTY", finding=finding))
returns.sort(key=lambda r: r["analysis_date"])
for i, r in enumerate(returns, start=1):
    rows["13_qlt_part_return_analysis"].append(dict(analysis_id=f"QA{i:06d}", **r))

# 14 guided procedures
PROC = [
    ("GP-0201", "Car door not closed within monitored time", "2104-7", "C40", [
        ("Read fault memory and door cycle counters with the service tool.", "Service tool", 10),
        ("Check door operator firmware version. If lower than 3.2, install 3.2 and run the door learn cycle before replacing any component.", "Service tool", 30),
        ("Inspect door sill and tracks for debris.", "", 10),
        ("Measure door belt tension and check pulleys for noise.", "Belt tension gauge", 20),
        ("Check light curtain alignment with the curtain test mode before replacing it.", "Service tool", 15),
        ("Replace only the component identified by the tests and clear fault codes.", "", 30)]),
    ("GP-0202", "Machine brake not releasing as commanded", "3305-7", "C20", [
        ("Read fault memory and brake monitoring timings with the service tool.", "Service tool", 10),
        ("Run the brake release test and compare commanded and monitored release.", "Service tool", 10),
        ("Inspect brake connector and coil resistance.", "Multimeter", 10),
        ("If the brake does not lift fully, replace the brake actuator and shims.", "", 60),
        ("Adjust air gap and run the brake torque test.", "Feeler gauge", 15)]),
    ("GP-0203", "Drive inverter heatsink temperature too high", "4201-0", "C60", [
        ("Read fault memory and heatsink temperature log with the service tool.", "Service tool", 10),
        ("Check inverter cooling fan operation and filter mat condition.", "", 20),
        ("If air flow is low, replace fan and filter mat.", "", 30),
        ("Run the inverter temperature rise test at rated load.", "Test weights", 30),
        ("Check thermistor value against a reference thermometer before replacing the thermistor board.", "Reference thermometer", 20),
        ("If the rise test fails with correct air flow, replace the drive inverter.", "", 180)]),
    ("GP-0204", "Traction motor winding temperature too high", "4105-0", "ALL", [
        ("Check traffic profile and motor starts per hour.", "Service tool", 10),
        ("Inspect and clean motor and drive ventilation.", "Compressed air", 30),
        ("Check motor fan thermal switch operation.", "", 30),
        ("Contact technical support if the fault persists.", "", 5)]),
    ("GP-0205", "Car stopping outside levelling zone", "1520-2", "ALL", [
        ("Read levelling error log per floor with the service tool.", "Service tool", 10),
        ("Check position tape and sensor alignment.", "", 15),
        ("Perform a floor-table relearn.", "Service tool", 45),
        ("If values are implausible after relearn, replace the car position sensor.", "", 30),
        ("Replace hoist ropes only if rope elongation measurement confirms the limit is exceeded.", "Rope gauge", 120)]),
]
for pid, title, fc, scope, steps in PROC:
    for i, (instr, tool, mins) in enumerate(steps, start=1):
        rows["14_svc_guided_procedure_steps"].append(dict(
            procedure_id=pid, procedure_title=title, fault_code=fc, controller_platform_scope=scope, step_number=i,
            instruction=instr, special_tool=tool, estimated_minutes=mins))

# ------------------------------------------------------------------------------------------------
# 5. Write
# ------------------------------------------------------------------------------------------------
os.makedirs(OUT, exist_ok=True)
for name, data in sorted(rows.items()):
    with open(os.path.join(OUT, name + ".csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(data[0].keys()), quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
        w.writeheader()
        for r in data:
            w.writerow({k: ("" if v is None else v) for k, v in r.items()})
    print(f"{name}.csv: {len(data)} rows, {len(data[0])} columns")

# generator ground truth, used only by the checks (never loaded into the graph)
facts = dict(truth={c["no"]: c["effective"] for c in tickets if c["story"]},
             connected={m["unit"]: m["connected"] for m in units},
             protagonists={k: dict(equipment_id=m["eq"], unit_tag=m["tag"], unit_code=m["unit"], config_code=m["cfg"])
                           for k, m in protagonists.items()})
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_facts.json"), "w") as fh:
    json.dump(facts, fh, indent=1)

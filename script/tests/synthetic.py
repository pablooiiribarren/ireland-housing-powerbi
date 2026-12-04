"""Synthetic fixtures for testing the scripts. NOT real data.

The PPR fixture mimics the published layout (cp1252, euro sign, dd/mm/yyyy)
and plants a known number of anomalies; EXPECTED lists the counts the
profiler must find. The CSO fixtures are tiny JSON-stat 2.0 documents using
the dimension and category labels seen in the PxStat metadata.
"""
from __future__ import annotations

import csv
import io
import itertools
import json
from pathlib import Path

HEADER = ["Date of Sale (dd/mm/yyyy)", "Address", "County", "Eircode", "Price (€)",
          "Not Full Market Price", "VAT Exclusive", "Description of Property",
          "Property Size Description"]
COUNTIES = ["Dublin", "Cork", "Galway"]
NEW = "New Dwelling house /Apartment"
SECOND = "Second-Hand Dwelling house /Apartment"
IRISH = "Teach/Árasán Cónaithe Atháimhe"
YEARS = range(2010, 2026)
PER_YEAR = 50

EXPECTED = {
    "rows": 16 * 50 + 2 + 1 + 5 + 4,   # base + exact dups + near-dup + bulk + 4 single anomalies
    "encoding": "cp1252",
    "bad_dates": 1,
    "bad_prices": 1,
    "exact_excess": 2,
    "exact_rows_in_groups": 4,
    "nd1_excess": 1,
    "bulk_groups": 1,
    "bulk_rows": 5,
    "lt_1000": 1,
    "gt_10m": 1,
    "nfmp_yes": 16 * 5 + 1,          # i % 10 == 3 in each year + the €500 row
}


def euro(x: float) -> str:
    return f"€{x:,.2f}"


def base_rows() -> list[list[str]]:
    rows = []
    for y in YEARS:
        for i in range(PER_YEAR):
            new = i % 5 == 0
            desc = NEW if new else (IRISH if i % 7 == 0 else SECOND)
            rows.append([f"{i % 28 + 1:02d}/{i % 12 + 1:02d}/{y}", f"{i} Main Street, Town {y}",
                         COUNTIES[i % 3], "", euro(100_000 + 1_000 * i + y),
                         "Yes" if i % 10 == 3 else "No", "Yes" if new else "No", desc, ""])
    return rows


def ppr_rows() -> list[list[str]]:
    rows = base_rows()
    rows.append(list(rows[1]))      # exact duplicate (i=1, not NFMP)
    rows.append(list(rows[2]))      # exact duplicate (i=2, not NFMP)
    nd = list(rows[4]); nd[1] = nd[1].lower().replace("street,", "street ,"); rows.append(nd)  # near-dup A
    for k in range(1, 6):           # one bulk group of 5 flats
        rows.append(["15/06/2020", f"Apt {k}, Oak Drive, Dublin 4", "Dublin", "", euro(2_000_000),
                     "No", "Yes", NEW, ""])
    rows.append(["10/03/2015", "1 Low Road", "Cork", "", euro(500), "Yes", "No", SECOND, ""])
    rows.append(["11/04/2021", "1 Big House", "Dublin", "", euro(12_000_000), "No", "No", SECOND, ""])
    rows.append(["12/05/2018", "2 Bad Price", "Galway", "", "€abc", "No", "No", SECOND, ""])
    rows.append(["31/02/2019", "3 Bad Date", "Galway", "", euro(250_000), "No", "No", SECOND, ""])
    return rows


def write_ppr_csv(path: Path) -> Path:
    buf = io.StringIO()
    w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    w.writerow(HEADER)
    w.writerows(ppr_rows())
    path.write_bytes(buf.getvalue().encode("cp1252"))
    return path


# ------------------------------------------------ fixtures for 8b / section 10
# Every expected value below was worked out by hand before the code existed.
IRISH_NEW = "Teach/Árasán Cónaithe Nua"
IRISH_NEW_MANGLED = "Teach/?ras?n C?naithe Nua"


def _row(date, address, county, price, nfmp="No", desc=SECOND):
    return [date, address, county, "", euro(price), nfmp, "No", desc, ""]


def diag_rows() -> list[list[str]]:
    c1 = _row("04/05/2020", "1 C Court", "Dublin", 300_000, desc=NEW)
    return [
        _row("02/03/2020", "1 A Street", "Dublin", 200_000),                   # group of 2
        _row("02/03/2020", "2 A Street", "Dublin", 200_000, "Yes", NEW),
        _row("02/03/2020", "1 B Street", "Cork", 150_500, desc=IRISH_NEW_MANGLED),  # group of 2
        _row("02/03/2020", "2 B Street", "Cork", 150_500, desc=IRISH_NEW),
        c1, _row("04/05/2020", "2 C Court", "Dublin", 300_000, desc=NEW),      # group of 3 ...
        _row("04/05/2020", "3 C Court", "Dublin", 300_000, desc=NEW), list(c1),  # ... + exact dup
        _row("09/03/2020", "1 D Road", "Dublin", 200_000),       # 7 days after group A
        _row("12/05/2020", "2 D Road", "Dublin", 300_000),       # 8 days after group C
        _row("01/07/2020", "9 Same Road", "Cork", 99_000),       # 7 days apart, same address
        _row("08/07/2020", "9 Same Road", "Cork", 99_000),
        _row("09/03/2020", "1 F Road", "Galway", 200_000),       # other county
        _row("03/08/2020", "1 G Road", "Dublin", 20_000),
        _row("04/08/2020", "1 H Road", "Dublin", 400_000),
        _row("05/08/2020", "2 H Road", "Dublin", 500_000),
        _row("04/01/2021", "1 I Hill", "Dublin", 6_000_000),     # R7
        _row("05/01/2021", "1 J Hill", "Cork", 24_999),          # R6c
        _row("06/01/2021", "1 K Hill", "Cork", 25_000),          # not R6c
        _row("07/01/2021", "1 L Hill", "Cork", 9_000),           # R6
    ]


EXPECTED_DIAG = {
    "alone": {"R3": 1, "R3b": 0, "R4": 1, "R5": 8, "R5b": 4, "R6": 1, "R6b": 4, "R6c": 3, "R7": 1, "R8": 4},
    # approved sequence; bulk groups are formed after R3/R3b (group C: 3 rows)
    "sequence": {"R1": 0, "R2": 0, "R3": 1, "R3b": 0, "R4": 1, "R5b": 3, "R6c": 3},   # no R7 step
    "r7_not_excluded": 1,
    "rows_after_price_rules": 12,
    "lt_25000": 3,
    "by_size": {"2": {"groups": 2, "rows": 4, "new_pct": 75.0, "round_pct": 50.0, "nfmp_pct": 25.0},
                "3-5": {"groups": 1, "rows": 4, "new_pct": 100.0, "round_pct": 0.0, "nfmp_pct": 0.0}},
    # pairs of rows with different addresses, exact duplicates removed
    "same_day_pairs": 5,
    "seven_day_pairs": 2,
    # medians without R3, R4, R6c; (none, R5b, R5, max diff %)
    "sens_2020_national": (200_000, 200_000, 200_000, 0.0),
    "sens_2020_dublin": (300_000, 300_000, 350_000, 16.67),
}

# ------------------------------------ approved sequence R3, R3b, R4, R5b, R6c
# Worked out by hand. Bulk groups (R5b) are formed after R3 and R3b, over all
# remaining rows (NFMP and cheap rows included).
def seq_rows() -> list[list[str]]:
    r = _row
    k = r("01/02/2020", "1 K Street", "Cork", 200_000)
    return [
        # exact duplicate must not push a pair to 3 rows
        k, list(k), r("01/02/2020", "2 K Street", "Cork", 200_000),
        # near-duplicate A: same date, county, price and normalised address
        r("03/02/2020", "5 Elm Road, Town", "Cork", 180_000), r("03/02/2020", "5 elm road  town", "Cork", 180_000),
        # near-duplicate must not push a pair to 3 rows
        r("04/02/2020", "1 M Hill", "Galway", 300_000), r("04/02/2020", "1, M HILL", "Galway", 300_000),
        r("04/02/2020", "2 M Hill", "Galway", 300_000),
        # group of 3, one NFMP: it still counts towards the group size
        r("05/02/2020", "1 N Way", "Dublin", 400_000, "Yes"), r("05/02/2020", "2 N Way", "Dublin", 400_000),
        r("05/02/2020", "3 N Way", "Dublin", 400_000),
        # cheap group of 3: removed by R5b, which comes before R6c
        r("06/02/2020", "1 O Park", "Dublin", 20_000), r("06/02/2020", "2 O Park", "Dublin", 20_000),
        r("06/02/2020", "3 O Park", "Dublin", 20_000),
        r("07/02/2020", "1 P Lane", "Cork", 24_000),
        r("08/02/2020", "1 Q Lane", "Cork", 250_000),
        # near-duplicate whose second copy is flagged NFMP: the flagged copy is the one kept
        r("09/02/2020", "4 Fir Road", "Cork", 210_000), r("09/02/2020", "4 FIR ROAD.", "Cork", 210_000, "Yes"),
    ]


EXPECTED_SEQ = {
    "rows": 18,
    "alone_r3b": 3,
    "sequence": {"R1": 0, "R2": 0, "R3": 1, "R3b": 3, "R4": 2, "R5b": 5, "R6c": 1},
    "rows_after_price_rules": 6,
}


# Last 15 calendar months, profiling date 2026-12-04: September 2025 .. November 2026
RECENT_DATES = ["31/08/2025", "01/09/2025", "28/09/2025", "15/11/2025", "30/11/2026", "02/12/2026"]
EXPECTED_RECENT = {"first": "2025-09", "last": "2026-11", "months": 15, "total": 4,
                   "nonzero": {"2025-09": 2, "2025-11": 1, "2026-11": 1}}


def contrast_rows() -> list[list[str]]:
    return ppr_rows() + [
        _row("13/06/2016", "7 Cheap Lane", "Cork", 24_999),          # counted
        _row("14/06/2016", "8 Cheap Lane", "Cork", 25_000),          # not below 25,000
        _row("15/06/2016", "9 Cheap Lane", "Cork", 10_000, "Yes"),   # NFMP, not counted
    ]


# National 2015: existing median 128,015 (CSO 100,000); new 124,515 (CSO 150,000);
# new x 1.135 = 141,324.5
EXPECTED_D_2015 = ["2015", "128,015", "100,000", "28.0", "124,515", "150,000", "-17.0", "141,325", "-5.8"]
EXPECTED_A_LT25K = {"2015": "0", "2016": "1"}


def write_rows(path: Path, rows: list[list[str]]) -> Path:
    buf = io.StringIO()
    w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    w.writerow(HEADER)
    w.writerows(rows)
    path.write_bytes(buf.getvalue().encode("cp1252"))
    return path


# ------------------------------------ VAT-aware rounding and the groups-of-2 control
# "Round": second-hand = multiple of 1,000; new = price x 1.135 within 1 euro of one.
def round_rows() -> list[list[str]]:
    r = _row
    w1 = r("01/04/2019", "1 W Road", "Galway", 180_000)
    return [
        # same-day groups of exactly 2: two round, one non-round, one mixed
        r("04/03/2019", "1 P Road", "Dublin", 250_000), r("04/03/2019", "2 P Road", "Dublin", 250_000),
        r("05/03/2019", "1 Q Road", "Dublin", 308_370, desc=NEW),     # x1.135 = 349,999.95
        r("05/03/2019", "2 Q Road", "Dublin", 308_370, desc=NEW),
        r("06/03/2019", "1 N Road", "Cork", 251_234), r("06/03/2019", "2 N Road", "Cork", 251_234),
        r("07/03/2019", "1 M Road", "Galway", 300_000),               # round
        r("07/03/2019", "2 M Road", "Galway", 300_000, desc=NEW),     # 340,500: not round
        # one row on a day and one 7 days later
        w1, list(w1),                                                 # exact duplicate removed
        r("08/04/2019", "2 W Road", "Galway", 180_000),
        r("02/04/2019", "1 X Road", "Cork", 181_111), r("09/04/2019", "2 X Road", "Cork", 181_111),
        r("06/05/2019", "1 Y Road", "Dublin", 220_000), r("13/05/2019", "2 Y Road", "Dublin", 220_000),
        # three rows on one day: neither a group of 2 nor a 1 + 1 pair
        r("03/06/2019", "1 T Road", "Dublin", 500_000), r("03/06/2019", "2 T Road", "Dublin", 500_000),
        r("03/06/2019", "3 T Road", "Dublin", 500_000), r("10/06/2019", "4 T Road", "Dublin", 500_000),
        # same address: never a pair
        r("01/07/2019", "9 Same Road", "Cork", 99_000), r("08/07/2019", "9 Same Road", "Cork", 99_000),
        r("02/07/2019", "8 Same Road", "Cork", 98_000), r("02/07/2019", "8  SAME ROAD", "Cork", 98_000),
        r("01/08/2019", "1 Z Road", "Dublin", 308_372, desc=NEW),     # x1.135 = 350,002.22: not round
    ]


# status: (rows, % multiple of 1,000 as recorded, % round by the VAT-aware definition)
EXPECTED_ROUND_STATUS = {"second-hand": (20, 80.0, 80.0), "new": (4, 25.0, 50.0)}
# price class: (same-day groups of 2, 1 + 1 pairs 7 days apart)
EXPECTED_PAIRS2 = {"round": (2, 2), "not round": (1, 1), "mixed": (1, 0)}

# Block E, contrast_rows(): year -> PPR excl. NFMP, CSO market, gap, CSO non-household, PPR > 5M
EXPECTED_E = {"2015": ["45", "360", "315", "24", "0"], "2021": ["46", "360", "314", "24", "1"]}
E_COLUMNS = ["PPR excl. NFMP", "CSO executions, market", "gap (CSO - PPR)", "CSO market, non-household",
             "PPR excl. NFMP, price > €5,000,000"]


# ---------------------------------------------------------------- JSON-stat

def jsonstat(label: str, dims: list[tuple[str, str, list[tuple[str, str]]]], value_fn,
             time_dim: str | None = None) -> dict:
    ids = [d[0] for d in dims]
    doc = {"version": "2.0", "class": "dataset", "label": label, "updated": "2026-11-18T11:00:00Z",
           "id": ids, "size": [len(d[2]) for d in dims], "dimension": {}, "role": {}}
    for did, dlabel, cats in dims:
        doc["dimension"][did] = {"label": dlabel, "category": {
            "index": [c for c, _ in cats], "label": {c: l for c, l in cats}}}
    if time_dim:
        doc["role"]["time"] = [time_dim]
    combos = itertools.product(*[d[2] for d in dims])
    doc["value"] = [value_fn(dict(zip([d[1] for d in dims], [c[1] for c in combo])),
                             dict(zip([d[1] for d in dims], [c[0] for c in combo]))) for combo in combos]
    return doc


MONTHS = [(f"{y}{m:02d}", f"{y} {m:02d}") for y in YEARS for m in range(1, 13)]
CO = [("-", "All Counties"), ("06", "Dublin"), ("12", "Cork"), ("17", "Galway")]


def hpm02() -> dict:
    def v(lab, code):
        if lab["Statistic"] == "Volume of Sales" and lab["Type of Buyer"] == "Non-Household Buyer":
            return 1.0 if lab["County"] != "All Counties" else 2.0
        if lab["Statistic"] == "Volume of Sales":
            return 10.0 if lab["County"] != "All Counties" else 30.0
        return 300000.0
    return jsonstat("Residential Dwelling Property Transactions", [
        ("STATISTIC", "Statistic", [("C01", "Volume of Sales"), ("C02", "Value of Sales"),
                                    ("C03", "Mean Sale Price"), ("C04", "Median Price")]),
        ("TLIST(M1)", "Month", MONTHS),
        ("C1", "County", CO),
        ("C2", "Dwelling Status", [("-", "All Dwelling Statuses"), ("01", "New"), ("02", "Existing")]),
        ("C3", "Stamp Duty Event", [("01", "Filings"), ("02", "Executions")]),
        ("C4", "Type of Buyer", [("-", "All Buyer Types"), ("01", "Household Buyer - All"),
                                 ("05", "Non-Household Buyer")]),
        ("C5", "Type of Sale", [("-", "All Sale Types"), ("01", "Market"), ("02", "Non-Market")]),
    ], v, time_dim="TLIST(M1)")


def hpa02() -> dict:
    return jsonstat("Residential Dwelling Property Transactions (annual)", [
        ("STATISTIC", "Statistic", [("C01", "Volume of Sales"), ("C04", "Median Price")]),
        ("TLIST(A1)", "Year", [(str(y), str(y)) for y in YEARS]),
        ("C1", "County", CO),
        ("C2", "Dwelling Status", [("-", "All Dwelling Statuses"), ("01", "New"), ("02", "Existing")]),
        ("C3", "Stamp Duty Event", [("01", "Filings"), ("02", "Executions")]),
        ("C4", "Type of Buyer", [("-", "All Buyer Types"), ("10", "Household Buyer - All")]),
        ("C5", "Type of Sale", [("-", "All Sale Types"), ("01", "Market")]),
    ], lambda lab, code: 120.0 if lab["Statistic"] == "Volume of Sales"
        else {"All Dwelling Statuses": 300000.0, "New": 150000.0, "Existing": 100000.0}[lab["Dwelling Status"]],
        time_dim="TLIST(A1)")


def hpm09() -> dict:
    return jsonstat("Residential Property Price Index", [
        ("STATISTIC", "Statistic", [("C01", "Residential Property Price Index (Base 2015=100)"),
                                    ("C02", "Percentage Change over 12 months for Residential Property Price Index (%)")]),
        ("TLIST(M1)", "Month", MONTHS),
        ("C1", "Type of Residential Property", [("-", "National - all residential properties"),
                                                ("04", "Dublin - all residential properties")]),
    ], lambda lab, code: 100.0 + (int(code["Month"][:4]) - 2015) * 5, time_dim="TLIST(M1)")


def write_cso(ref_dir: Path) -> None:
    ref_dir.mkdir(parents=True, exist_ok=True)
    for name, fn in [("HPM02", hpm02), ("HPA02", hpa02), ("HPM09", hpm09)]:
        (ref_dir / f"{name}.json").write_text(json.dumps(fn()), encoding="utf-8")


# prepare_ref: expected shape of the CSVs made from the synthetic JSON-stat.
# HPM09 fixture: 2 statistics x 192 months x 2 series = 768 rows.
# HPA02 fixture: 2 x 16 years x 4 counties x 3 statuses x 2 events x 2 buyers x 2 sale types = 3,072.
HPM09_HEADER = ["month", "series_code", "series", "statistic", "value"]
HPA02_HEADER = ["year", "county", "dwelling_status", "stamp_duty_event", "buyer_type", "sale_type",
                "statistic", "value"]
EXPECTED_REF = {"rppi_rows": 768, "hpa02_rows": 3072}

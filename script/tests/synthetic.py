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
    "alone": {"R3": 1, "R4": 1, "R5": 8, "R5b": 4, "R6": 1, "R6b": 4, "R6c": 3, "R7": 1, "R8": 4},
    "sequence": {"R1": 0, "R2": 0, "R3": 1, "R4": 1, "R5": 6, "R6": 1},   # no R7 step
    "r7_not_excluded": 1,
    "rows_after_price_rules": 11,
    "lt_25000": 3,
    "by_size": {"2": {"groups": 2, "rows": 4, "new_pct": 75.0, "round_1000_pct": 50.0, "nfmp_pct": 25.0},
                "3-5": {"groups": 1, "rows": 4, "new_pct": 100.0, "round_1000_pct": 100.0, "nfmp_pct": 0.0}},
    # pairs of rows with different addresses, exact duplicates removed
    "same_day_pairs": 5,
    "seven_day_pairs": 2,
    # medians without R3, R4, R6c; (none, R5b, R5, max diff %)
    "sens_2020_national": (200_000, 200_000, 200_000, 0.0),
    "sens_2020_dublin": (300_000, 300_000, 350_000, 16.67),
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
        ("C4", "Type of Buyer", [("-", "All Buyer Types"), ("10", "Household Buyer - All")]),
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

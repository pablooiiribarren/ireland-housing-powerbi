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
        ("C2", "Dwelling Status", [("-", "All Dwelling Statuses")]),
        ("C3", "Stamp Duty Event", [("01", "Filings"), ("02", "Executions")]),
        ("C4", "Type of Buyer", [("-", "All Buyer Types"), ("10", "Household Buyer - All")]),
        ("C5", "Type of Sale", [("-", "All Sale Types"), ("01", "Market")]),
    ], lambda lab, code: 120.0 if lab["Statistic"] == "Volume of Sales" else 300000.0, time_dim="TLIST(A1)")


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

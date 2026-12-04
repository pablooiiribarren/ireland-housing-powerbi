#!/usr/bin/env python3
"""Second, independent computation of every figure the model has to reproduce.

  python script/verify.py expected     raw data -> docs/expected_metrics.json
  python script/verify.py compare      export the model's values with DAX (Power BI Desktop open
                                       with the project) -> docs/model_export.json, compare them with
                                       the expected values, then check that injected errors are caught
  python script/verify.py compare --no-export    compare the last export again

Standard library only. It deliberately imports nothing from common.py or
profile_raw.py: parsing, rules, strata and indices are written again here (and
the RPPI is read from the JSON-stat file, not from the CSV the model loads), so
that agreement with the model means two implementations agree.
Tests: script/tests/test_verify.py.
"""
from __future__ import annotations

import argparse
import copy
import csv
import datetime as dt
import hashlib
import io
import itertools
import json
import math
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PPR_CSV = ROOT / "data" / "raw" / "PPR-ALL.csv"
HPM09 = ROOT / "data" / "ref" / "HPM09.json"
EXPECTED = ROOT / "docs" / "expected_metrics.json"
EXPORT = ROOT / "docs" / "model_export.json"
EXPORT_SCRIPT = ROOT / "script" / "export_measures.ps1"
TOLERANCE = 1e-9        # relative; counts and euro medians must match exactly in practice

# ------------------------------------------------------------ definitions
YEARS = list(range(2015, 2026))
BASE_YEAR = 2015
MIN_STRATUM_N = 30      # below this in any year, a county's new and second-hand strata are merged
BULK_MIN, BULK_ALT_MIN = 3, 2   # R5b (main rule) and R5 (sensitivity)
PRICE_FLOOR = 25_000            # R6c
STATUS = {
    "New Dwelling house /Apartment": "New",
    "Teach/Árasán Cónaithe Nua": "New",
    "Teach/?ras?n C?naithe Nua": "New",
    "Second-Hand Dwelling house /Apartment": "Second-hand",
    "Teach/Árasán Cónaithe Atháimhe": "Second-hand",
}
ADDRESS_CHARS = frozenset("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZÁÉÍÓÚ")
REASONS = ("Included", "Not full market price", "Bulk sale (R5b)", "Below EUR 25,000")
AREAS = ("Dublin", "Rest of Ireland", "Ireland")
RPPI_SERIES = {
    "Dublin": "Dublin - all residential properties",
    "Rest of Ireland": "National excluding Dublin - all residential properties",
    "Ireland": "National - all residential properties",
}
RPPI_STATISTIC = "Residential Property Price Index"


# ------------------------------------------------------------ register
def read_register(path: Path) -> list[list[str]]:
    with open(path, encoding="cp1252", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        expected = ["Date of Sale", "Address", "County", "Eircode", "Price", "Not Full Market Price",
                    "VAT Exclusive", "Description of Property", "Property Size Description"]
        if len(header) != len(expected) or not all(h.startswith(e) for h, e in zip(header, expected)):
            raise ValueError(f"unexpected header: {header}")
        return list(reader)


def address_key(text: str) -> str:
    return " ".join("".join(c if c in ADDRESS_CHARS else " " for c in text.upper()).split())


def build_sales(rows: list[list[str]]) -> tuple[list[dict], dict]:
    """R3, R3b, flags and exclusion reason. One dict per row kept."""
    seen_raw, near_rows, kept = set(), {}, []
    removed_r3 = removed_r3b = 0
    for row in rows:
        raw = tuple(row)
        if raw in seen_raw:
            removed_r3 += 1
            continue
        seen_raw.add(raw)
        date_s, address, county, _eircode, price_s, nfmp, _vat, description, _size = row
        day, month, year = date_s.strip().split("/")
        date = dt.date(int(year), int(month), int(day))
        price = float(price_s.replace("€", "").replace(",", "").strip())
        addr = address_key(address)
        if nfmp not in ("Yes", "No"):
            raise ValueError(f"unexpected Not Full Market Price value: {nfmp!r}")
        sale = {"date": date, "year": date.year, "county": county, "price": price, "addr": addr,
                "status": STATUS.get(description), "nfmp": nfmp == "Yes"}
        near = (date, county, price, addr)
        if near in near_rows:
            removed_r3b += 1
            # one row per near-duplicate: the first one, unless only a later copy is flagged NFMP
            if sale["nfmp"] and not kept[near_rows[near]]["nfmp"]:
                kept[near_rows[near]] = sale
            continue
        near_rows[near] = len(kept)
        kept.append(sale)

    group_rows, group_addrs = Counter(), defaultdict(set)
    for s in kept:
        k = (s["date"], s["price"], s["county"])
        group_rows[k] += 1
        group_addrs[k].add(s["addr"])
    for s in kept:
        k = (s["date"], s["price"], s["county"])
        multi = len(group_addrs[k]) >= 2
        s["bulk_r5b"] = multi and group_rows[k] >= BULK_MIN
        s["bulk_r5"] = multi and group_rows[k] >= BULK_ALT_MIN
        s["below"] = s["price"] < PRICE_FLOOR
        s["reason"] = ("Not full market price" if s["nfmp"] else "Bulk sale (R5b)" if s["bulk_r5b"]
                       else "Below EUR 25,000" if s["below"] else "Included")
        s["included"] = s["reason"] == "Included"
        s["area"] = "Dublin" if s["county"] == "Dublin" else "Rest of Ireland"
    return kept, {"raw": len(rows), "removed_R3": removed_r3, "removed_R3b": removed_r3b, "fact_sale": len(kept)}


# ------------------------------------------------------------ RPPI (JSON-stat)
def rppi_annual(doc: dict) -> dict[tuple[str, int], float]:
    """(series label, year) -> mean of the 12 monthly index values; years with a gap are left out."""
    ids, sizes = doc["id"], doc["size"]
    cats = []
    for dim in ids:
        cat = doc["dimension"][dim]["category"]
        index = cat["index"]
        codes = index if isinstance(index, list) else sorted(index, key=index.get)
        cats.append([(c, cat["label"][c]) for c in codes])
    labels = {doc["dimension"][d]["label"]: i for i, d in enumerate(ids)}
    i_stat, i_month = labels["Statistic"], labels["Month"]
    i_series = labels["Type of Residential Property"]
    months: dict[tuple[str, int], list[float]] = defaultdict(list)
    values = doc["value"]
    for pos, combo in enumerate(itertools.product(*[range(n) for n in sizes])):
        value = values[pos] if isinstance(values, list) else values.get(str(pos))
        if value is None or cats[i_stat][combo[i_stat]][1] != RPPI_STATISTIC:
            continue
        year = int(cats[i_month][combo[i_month]][0][:4])
        months[(cats[i_series][combo[i_series]][1], year)].append(float(value))
    return {k: sum(v) / len(v) for k, v in months.items() if len(v) == 12}


# ------------------------------------------------------------ measures
def median(values: list[float]):
    return float(statistics.median(values)) if values else None


def ratio100(a, b):
    return None if a is None or b is None else a / b * 100


def merged_counties(sales: list[dict], years: list[int], min_n: int) -> list[str]:
    n = Counter((s["county"], s["status"], s["year"]) for s in sales if s["included"])
    counties = sorted({s["county"] for s in sales})
    return [c for c in counties
            if any(n[(c, st, y)] < min_n for st in ("New", "Second-hand") for y in years)]


def stratum(s: dict, merged: set[str]) -> tuple[str, str]:
    return (s["county"], "All" if s["county"] in merged else s["status"])


def stratified_index(prices: dict, strata: list, year: int):
    """Laspeyres: base-year sales counts as fixed weights on stratum median ratios."""
    if not strata:
        return None
    total = weighted = 0.0
    for k in strata:
        base, current = prices.get((k, BASE_YEAR)), prices.get((k, year))
        if not base or not current:
            return None  # never reweight silently over a missing stratum
        total += len(base)
        weighted += len(base) * median(current) / median(base)
    return weighted / total * 100


def compute(rows: list[list[str]], rppi_doc: dict, years: list[int] = YEARS,
            min_n: int = MIN_STRATUM_N) -> dict:
    sales, counts = build_sales(rows)
    if any(s["status"] is None for s in sales):
        raise ValueError("unmapped Description of Property value")
    rppi = rppi_annual(rppi_doc)
    in_years = [s for s in sales if s["year"] in set(years)]
    merged = merged_counties(sales, years, min_n)
    merged_set = set(merged)

    reason = Counter(s["reason"] for s in sales)
    reason_years = Counter(s["reason"] for s in in_years)
    counts["reason_all_years"] = {r: reason[r] for r in REASONS}
    counts["reason_in_years"] = {r: reason_years[r] for r in REASONS}
    counts["flags"] = {"is_nfmp": sum(s["nfmp"] for s in sales),
                       "is_bulk_r5b": sum(s["bulk_r5b"] for s in sales),
                       "is_bulk_r5": sum(s["bulk_r5"] for s in sales),
                       "is_below_25k": sum(s["below"] for s in sales)}
    status = Counter(s["status"] for s in sales)
    counts["status"] = {"New": status["New"], "Second-hand": status["Second-hand"]}
    by_year = Counter(s["year"] for s in sales)
    counts["by_year"] = {str(y): by_year[y] for y in sorted(by_year)}
    counts["included_over_5m"] = sum(s["included"] and s["price"] > 5_000_000 for s in sales)

    # price lists by (stratum, year) and by (geography, year)
    by_stratum: dict = defaultdict(list)
    geo: dict = defaultdict(list)
    n_sales: Counter = Counter()
    variants: dict = defaultdict(list)
    for s in in_years:
        keys = (("county", s["county"]), ("area", s["area"]), ("area", "Ireland"))
        for g in keys:
            n_sales[(g, s["year"])] += 1
        if not s["nfmp"] and not s["below"]:
            for g in keys:
                variants[(g, s["year"], "none")].append(s["price"])
                if not s["bulk_r5b"]:
                    variants[(g, s["year"], "R5b")].append(s["price"])
                if not s["bulk_r5"]:
                    variants[(g, s["year"], "R5")].append(s["price"])
        if s["included"]:
            by_stratum[(stratum(s, merged_set), s["year"])].append(s["price"])
            for g in keys:
                geo[(g, s["year"])].append(s["price"])

    counties = sorted({s["county"] for s in sales})
    strata_of = {c: sorted({k for (k, y) in by_stratum if k[0] == c and y == BASE_YEAR}) for c in counties}
    area_strata = {
        "Dublin": [k for c in counties if c == "Dublin" for k in strata_of[c]],
        "Rest of Ireland": [k for c in counties if c != "Dublin" for k in strata_of[c]],
        "Ireland": [k for c in counties for k in strata_of[c]],
    }

    def block(g: tuple[str, str], strata: list) -> dict:
        out = {}
        base = median(geo.get((g, BASE_YEAR), []))
        for y in years:
            med = median(geo.get((g, y), []))
            out[str(y)] = {"sales": n_sales[(g, y)], "included": len(geo.get((g, y), [])), "median": med,
                           "median_index": ratio100(med, base),
                           "stratified_index": stratified_index(by_stratum, strata, y)}
        return out

    annual = {}
    for area in AREAS:
        annual[area] = block(("area", area), area_strata[area])
        for y in years:
            r = annual[area][str(y)]
            r["rppi"] = rppi.get((RPPI_SERIES[area], y))
            mi, si = r["median_index"], r["stratified_index"]
            r["mix_gap"] = None if mi is None or si is None else mi - si
            r["residual_gap"] = None if si is None or r["rppi"] is None else si - r["rppi"]

    sensitivity = {}
    for area in AREAS:
        sensitivity[area] = {}
        for y in years:
            sensitivity[area][str(y)] = {
                rule: {"n": len(variants.get((("area", area), y, rule), [])),
                       "median": median(variants.get((("area", area), y, rule), []))}
                for rule in ("none", "R5b", "R5")}

    sizes = [len(v) for (k, y), v in by_stratum.items()]
    all_cells = [len(by_stratum.get((k, y), [])) for k in area_strata["Ireland"] for y in years]
    return {
        "rows": counts,
        "strata": {
            "min_n_threshold": min_n,
            "merged_counties": merged,
            "count": {a: len(area_strata[a]) for a in AREAS},
            "smallest_cell": min(all_cells) if all_cells else (min(sizes) if sizes else None),
            "base_weights": {f"{c}|{st}": len(by_stratum[((c, st), BASE_YEAR)])
                             for c, st in area_strata["Ireland"]},
        },
        "annual": annual,
        "county": {c: block(("county", c), strata_of[c]) for c in counties},
        "sensitivity": sensitivity,
    }


# ------------------------------------------------------------ comparison with the model
KEYS = {"reasons": ("exclusion_reason",), "totals": (), "by_year": ("year",), "strata": ("stratum",),
        "annual": ("area", "year"), "county": ("county", "year"), "sensitivity": ("area", "year")}


def expected_tables(E: dict) -> dict[str, list[dict]]:
    """The expected values, shaped like the DAX query results in script/dax/."""
    r = E["rows"]
    return {
        "reasons": [{"exclusion_reason": k, "all_years": v, "in_years": r["reason_in_years"][k]}
                    for k, v in r["reason_all_years"].items()],
        "totals": [{"fact_rows": r["fact_sale"], **r["flags"], "new": r["status"]["New"],
                    "second_hand": r["status"]["Second-hand"], "included_over_5m": r["included_over_5m"],
                    "unmatched_date": 0, "unmatched_county": 0, "unmatched_status": 0}],
        "by_year": [{"year": int(y), "sales": n} for y, n in r["by_year"].items()],
        "strata": [{"stratum": k.replace("|", " | "), "weight": v}
                   for k, v in E["strata"]["base_weights"].items()],
        "annual": [{"area": a, "year": int(y), **v} for a, ys in E["annual"].items() for y, v in ys.items()],
        "county": [{"county": c, "year": int(y), **v} for c, ys in E["county"].items() for y, v in ys.items()],
        "sensitivity": [{"area": a, "year": int(y),
                         **{f"{m}_{rule.lower()}": v[rule][m] for rule in ("none", "R5b", "R5")
                            for m in ("n", "median")}}
                        for a, ys in E["sensitivity"].items() for y, v in ys.items()],
    }


def same(expected, actual) -> bool:
    if expected is None or actual is None:
        return expected is None and actual is None
    if isinstance(expected, str):
        return expected == actual
    return math.isclose(expected, actual, rel_tol=TOLERANCE, abs_tol=TOLERANCE)


def compare(E: dict, export: dict) -> tuple[list[str], int]:
    """Every expected value against the model's, both ways. Returns (differences, values compared)."""
    diffs: list[str] = []
    compared = 0
    for table, rows in expected_tables(E).items():
        if table not in export:
            diffs.append(f"{table}: missing from the export")
            continue
        keys = KEYS[table]
        actual: dict = {}
        for row in export[table]:
            k = tuple(row.get(c) for c in keys)
            if k in actual:
                diffs.append(f"{table} {k}: duplicated row")
            actual[k] = row
        for row in rows:
            k = tuple(row[c] for c in keys)
            got = actual.pop(k, None)
            if got is None:
                diffs.append(f"{table} {k}: row missing in the model")
                continue
            for column, value in row.items():
                if column in keys:
                    continue
                compared += 1
                if column not in got or not same(value, got[column]):
                    diffs.append(f"{table} {k} {column}: expected {value}, model {got.get(column, 'absent')}")
        diffs += [f"{table} {k}: row not expected" for k in actual]
    return diffs, compared


def self_test(E: dict, export: dict) -> list[str]:
    """Inject errors into a copy of a passing export; return those the comparison misses."""
    def first_number(table, column):
        def change(x):
            row = next(r for r in x[table] if r.get(column) is not None)
            row[column] += 1
        return change

    def blank(x):
        next(r for r in x["annual"] if r.get("rppi") is not None)["rppi"] = None

    def tiny(x):
        row = next(r for r in x["annual"] if r.get("stratified_index") is not None)
        row["stratified_index"] *= 1 + 1e-6

    def relabel(x):
        x["strata"][0]["stratum"] += " (changed)"

    mutations = {
        "included count + 1": first_number("reasons", "all_years"),
        "fact rows + 1": first_number("totals", "fact_rows"),
        "a year's row count + 1": first_number("by_year", "sales"),
        "stratum weight + 1": first_number("strata", "weight"),
        "annual median + 1 euro": first_number("annual", "median"),
        "stratified index x (1 + 1e-6)": tiny,
        "RPPI blanked": blank,
        "county median + 1 euro": first_number("county", "median"),
        "sensitivity median + 1 euro": first_number("sensitivity", "median_r5"),
        "row removed": lambda x: x["county"].pop(),
        "row added": lambda x: x["annual"].append({**x["annual"][0], "year": 2099}),
        "stratum renamed": relabel,
        "table removed": lambda x: x.pop("sensitivity"),
    }
    missed = []
    for name, change in mutations.items():
        bad = copy.deepcopy(export)
        change(bad)
        if not compare(E, bad)[0]:
            missed.append(name)
    return missed


def run_compare(export: bool) -> int:
    E = json.loads(EXPECTED.read_text(encoding="utf-8"))
    stale = [p for p, h in E["meta"]["inputs"].items() if (ROOT / p).exists() and sha256(ROOT / p) != h]
    if stale:
        print(f"[FAIL] expected_metrics.json was computed from other versions of {stale}")
        return 1
    if export:
        fresh = EXPORT.with_name(EXPORT.name + ".new")  # keep the last good export if this one fails
        fresh.unlink(missing_ok=True)
        done = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                               str(EXPORT_SCRIPT), "-Out", str(fresh)], timeout=600)
        if done.returncode != 0 or not fresh.exists():
            print("[FAIL] could not export from the model")
            return 1
        fresh.replace(EXPORT)
    result = json.loads(EXPORT.read_text(encoding="utf-8-sig"))
    diffs, n = compare(E, result)
    for d in diffs[:40]:
        print(f"[FAIL] {d}")
    print(f"{n:,} values compared, {len(diffs)} differences")
    if diffs:
        return 1
    missed = self_test(E, result)
    if missed:
        print(f"[FAIL] injected errors not detected: {missed}")
        return 1
    print("[OK]   model matches docs/expected_metrics.json; 13 injected errors all detected")
    return 0


# ------------------------------------------------------------ command line
def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_expected() -> int:
    result = compute(read_register(PPR_CSV), json.loads(HPM09.read_text(encoding="utf-8")))
    meta = {"script": "script/verify.py expected",
            "inputs": {p.relative_to(ROOT).as_posix(): sha256(p) for p in (PPR_CSV, HPM09)},
            "definitions": {"years": [YEARS[0], YEARS[-1]], "base_year": BASE_YEAR,
                            "min_stratum_n": MIN_STRATUM_N, "bulk_min_rows": BULK_MIN,
                            "bulk_sensitivity_min_rows": BULK_ALT_MIN, "price_floor": PRICE_FLOOR,
                            "rppi_series": RPPI_SERIES}}
    text = json.dumps({"meta": meta, **result}, indent=1, ensure_ascii=False) + "\n"
    EXPECTED.write_bytes(text.encode("utf-8"))
    print(f"[OK] {EXPECTED.relative_to(ROOT).as_posix()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["expected", "compare"])
    ap.add_argument("--no-export", action="store_true", help="compare the last export again")
    args = ap.parse_args(argv)
    return write_expected() if args.command == "expected" else run_compare(not args.no_export)


if __name__ == "__main__":
    sys.exit(main())

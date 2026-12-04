#!/usr/bin/env python3
"""Second, independent computation of every figure the model has to reproduce.

  python script/verify.py expected     raw data -> docs/expected_metrics.json
  python script/verify.py compare      export the model's values with DAX (Power BI Desktop open
                                       with the project) -> docs/model_export.json, compare them with
                                       the expected values, then check that injected errors are caught
  python script/verify.py compare --no-export    compare the last export again
  python script/verify.py readme       the figures of README.md and README.es.md against the expected
                                       values and the manifest (--write regenerates the figure blocks)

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
import random
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PPR_CSV = ROOT / "data" / "raw" / "PPR-ALL.csv"
HPM09 = ROOT / "data" / "ref" / "HPM09.json"
EXPECTED = ROOT / "docs" / "expected_metrics.json"
EXPORT = ROOT / "docs" / "model_export.json"
SUMMARY = ROOT / "docs" / "profiling_summary.json"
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
# what the report shows (dim column fact_sale[exclusion_label]); the query's own value stays as it is
REASON_LABELS = {"Below EUR 25,000": "Below €25,000", "Bulk sale (R5b)": "Probable bulk sale (R5b)"}
AREAS = ("Dublin", "Rest of Ireland", "Ireland")
RPPI_SERIES = {
    "Dublin": "Dublin - all residential properties",
    "Rest of Ireland": "National excluding Dublin - all residential properties",
    "Ireland": "National - all residential properties",
}
RPPI_STATISTIC = "Residential Property Price Index"
MANIFEST = ROOT / "data" / "manifest.json"
REPORT_DIR = ROOT / "powerbi" / "ireland-housing.Report"
DAX_DIR = ROOT / "script" / "dax"
DUBLIN_COLOUR, REST_COLOUR = "#0072B2", "#D55E00"     # Okabe-Ito blue and vermillion
SOURCES = (  # manifest path -> name shown, attribution
    ("data/raw/PPR-ALL.zip", "Residential Property Price Register", "Property Services Regulatory Authority"),
    ("data/ref/HPM09.json", "CSO HPM09: Residential Property Price Index", "Government of Ireland / CSO"),
    ("data/ref/HPA02.json", "CSO HPA02: residential dwelling transactions", "Government of Ireland / CSO"),
)
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December")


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


# ------------------------------------------------------------ sensitivities published beside the results
VAT_NEW = 1.135       # VAT added to new homes, which the register records without it


def robustness(sales: list[dict], merged: set[str], years: list[int]) -> dict:
    """Per area: rises with VAT added to new homes (three rules), the stratified rise with value weights
    instead of counts (main rule), and the share of new and second-hand sales that R5b leaves out."""
    base, last = BASE_YEAR, years[-1]
    inside = [s for s in sales if s["year"] in set(years) and not s["nfmp"] and not s["below"]]
    out: dict = {}
    for area in ("Dublin", "Rest of Ireland"):
        mine = [s for s in inside if s["area"] == area]
        result: dict = {"vat": {}}
        for rule, flag in (("none", None), ("R5b", "bulk_r5b"), ("R5", "bulk_r5")):
            kept = [s for s in mine if flag is None or not s[flag]]
            for vat in ((True, False) if rule == "R5b" else (True,)):
                prices: dict = defaultdict(list)
                whole: dict = defaultdict(list)
                for s in kept:
                    price = s["price"] * (VAT_NEW if vat and s["status"] == "New" else 1)
                    prices[(stratum(s, merged), s["year"])].append(price)
                    whole[s["year"]].append(price)
                strata = sorted({k for (k, y) in prices if y == base})
                complete = all((k, last) in prices for k in strata) and strata and whole[last]
                if vat:
                    result["vat"][rule] = {
                        "median_change": median(whole[last]) / median(whole[base]) - 1 if complete else None,
                        "stratified_change": stratified_index(prices, strata, last) / 100 - 1 if complete else None}
                else:       # value weights, register prices
                    total = sum(sum(prices[(k, base)]) for k in strata)
                    result["value_weighted_change"] = (sum(
                        sum(prices[(k, base)]) * median(prices[(k, last)]) / median(prices[(k, base)])
                        for k in strata) / total - 1) if complete else None
        result["bulk_share"] = {}
        for status in ("New", "Second-hand"):
            group = [s for s in mine if s["status"] == status]
            result["bulk_share"][status] = 100 * sum(s["bulk_r5b"] for s in group) / len(group) if group else None
        out[area] = result
    return out


def _flat(node, prefix=""):
    if not isinstance(node, dict):
        return {prefix: node}
    return {k: v for key, value in node.items() for k, v in _flat(value, f"{prefix}/{key}").items()}


def robustness_agreement(first: dict, second: dict | None) -> list[str]:
    if not second:
        return ["no second computation of the sensitivities: run script/profile_raw.py"]
    a, b = _flat(first), _flat(second)
    return [f"sensitivity {k}: {a.get(k)} against {b.get(k)}" for k in sorted(set(a) | set(b))
            if k not in a or k not in b or not same(a[k], b[k])]


def rules_agreement(rows: dict, sequential: dict | None) -> list[str]:
    """Rows removed by each cleaning rule, here and in profile_raw.py."""
    if not sequential:
        return ["no rule counts from script/profile_raw.py"]
    other = {name.split()[0]: n for name, n in sequential.items()}
    removed = rows["reason_all_years"]
    mine = {"R3": rows["removed_R3"], "R3b": rows["removed_R3b"], "R4": removed["Not full market price"],
            "R5b": removed["Bulk sale (R5b)"], "R6c": removed["Below EUR 25,000"]}
    return [f"rule {k}: {v} rows here, {other.get(k)} in profile_raw.py" for k, v in mine.items() if other.get(k) != v]


def model_hash(definition: Path) -> str:
    """Of the tables and queries of the model, whatever the line endings."""
    digest = hashlib.sha256()
    for path in sorted(definition.glob("tables/*.tmdl")) + sorted(definition.glob("expressions.tmdl")):
        digest.update(path.name.encode() + path.read_bytes().replace(bytes([13, 10]), bytes([10])))
    return digest.hexdigest()


# ------------------------------------------------------------ how many bulk-looking groups chance would give
CHANCE_REPS = 20
CHANCE_ROWS = ("round_pairs", "not_round_pairs", "pairs", "groups_of_3", "rows_3plus")


def round_price(price: float, status: str) -> bool:
    """Second-hand: a multiple of 1,000. New (recorded without VAT): price x 1.135 within 1 euro of one."""
    if status == "Second-hand":
        return price % 1000 == 0
    rest = (price * 1.135) % 1000
    return status == "New" and min(rest, 1000 - rest) <= 1 + 1e-6


def _tally(items) -> Counter:
    """items: (date, county, price, address, round). Groups with the same date, county and price."""
    groups: dict = defaultdict(list)
    for date, county, price, addr, is_round in items:
        groups[(date, county, price)].append((addr, is_round))
    out: Counter = Counter()
    for group in groups.values():
        if len(group) < 2 or len({addr for addr, _ in group}) < 2:
            continue
        if len(group) == 2:
            out["pairs"] += 1
            out["round_pairs"] += all(is_round for _, is_round in group)
            out["not_round_pairs"] += not any(is_round for _, is_round in group)
        else:
            out["rows_3plus"] += len(group)
            out["groups_of_3"] += len(group) == 3
    return out


def chance_groups(sales: list[dict], reps: int = CHANCE_REPS) -> dict:
    """Groups in the data and groups expected by chance: prices are shuffled among the sales of the same
    county, month and dwelling status. "all" shuffles every sale; "without_3plus" first takes out the
    sales in observed groups of 3 or more, whose repeated prices would otherwise feed the chance."""
    size = Counter((s["date"], s["county"], s["price"]) for s in sales)
    result = {"observed": _tally((s["date"], s["county"], s["price"], s["addr"],
                                  round_price(s["price"], s["status"])) for s in sales)}
    pools = {"all": sales,
             "without_3plus": [s for s in sales if size[(s["date"], s["county"], s["price"])] < BULK_MIN]}
    for name, pool in pools.items():
        cells: dict = defaultdict(list)
        for s in pool:
            cells[(s["county"], s["date"].year, s["date"].month, s["status"])].append(s)
        total: Counter = Counter()
        for seed in range(reps):
            rng = random.Random(seed)
            items = []
            for cell in cells.values():
                prices = [(s["price"], round_price(s["price"], s["status"])) for s in cell]
                rng.shuffle(prices)
                items += [(s["date"], s["county"], p, s["addr"], r) for s, (p, r) in zip(cell, prices)]
            total += _tally(items)
        result[name] = {k: total[k] / reps for k in CHANCE_ROWS}
    result["observed"] = {k: result["observed"][k] for k in CHANCE_ROWS}
    return result


def chance_shares(chance: dict) -> dict[str, tuple[float, float]]:
    """Per row: share of the observed number that chance gives, lowest and highest of the two variants (%)."""
    shares = {}
    for key in CHANCE_ROWS:
        observed = chance["observed"][key]
        values = [chance[v][key] / observed * 100 if observed else 0.0 for v in ("without_3plus", "all")]
        shares[key] = (min(values), max(values))
    return shares


def chance_agreement(first: dict, second: dict | None, points: float = 1.0) -> list[str]:
    """The two routes of the estimate: same observed counts, shares within `points` of each other."""
    if not second:
        return ["no second chance estimate: run script/profile_raw.py"]
    problems = []
    for key in CHANCE_ROWS:
        observed = first["observed"][key]
        if second["observed"][key] != observed:
            problems.append(f"chance: observed {key} {observed} against {second['observed'][key]}")
            continue
        for variant in ("all", "without_3plus"):
            gap = abs(first[variant][key] - second[variant][key]) / observed * 100 if observed else 0.0
            if gap > points:
                problems.append(f"chance: {key} ({variant}) differs by {gap:.1f} points between the two routes")
    return problems


# ------------------------------------------------------------ row counts of the model tables
HPA02 = ROOT / "data" / "ref" / "HPA02.json"
CALENDAR = (dt.date(2005, 1, 1), dt.date(2026, 12, 31))     # the date table
COUNTY_COUNT = 26


def _categories(doc: dict, label: str) -> list[str]:
    dim = next(d for d in doc["id"] if doc["dimension"][d]["label"] == label)
    return list(doc["dimension"][dim]["category"]["label"].values())


def table_rows(fact_sale: int, hpm09: dict, hpa02: dict) -> dict[str, int]:
    """Rows each table of the model must have, from the register counts and the CSO JSON-stat files."""
    labels = [hpm09["dimension"][d]["label"] for d in hpm09["id"]]
    i_stat = labels.index("Statistic")
    stats = _categories(hpm09, "Statistic")
    values = hpm09["value"]
    index_rows = 0
    for pos, combo in enumerate(itertools.product(*[range(n) for n in hpm09["size"]])):
        value = values[pos] if isinstance(values, list) else values.get(str(pos))
        index_rows += value is not None and stats[combo[i_stat]] == RPPI_STATISTIC
    counties = [c for c in _categories(hpa02, "County") if c != "All Counties"]
    cso_rows = (len(_categories(hpa02, "Year")) * len(counties) * len(_categories(hpa02, "Dwelling Status"))
                * len(_categories(hpa02, "Type of Sale")))
    return {"fact_sale": fact_sale, "fact_rppi": index_rows, "fact_cso_transactions": cso_rows,
            "dim_date": (CALENDAR[1] - CALENDAR[0]).days + 1, "dim_geography": COUNTY_COUNT, "dim_property": 2,
            "dim_rppi_series": len(_categories(hpm09, "Type of Residential Property")),
            "dim_source": len(SOURCES)}


def compare_table(expected: dict, rows: list[dict]) -> list[str]:
    got = rows[0] if rows else {}
    return [f"tables {name}: expected {value} rows, model {got.get(name, 'absent')}"
            for name, value in expected.items() if got.get(name) != value]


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
    stratum_rule: dict = {rule: defaultdict(list) for rule in ("none", "R5b", "R5")}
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
            for rule, dropped in (("none", False), ("R5b", s["bulk_r5b"]), ("R5", s["bulk_r5"])):
                if not dropped:
                    stratum_rule[rule][(stratum(s, merged_set), s["year"])].append(s["price"])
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

    # change from the base year to the last one under each bulk-sale rule
    by_rule: dict = {}
    for area in ("Dublin", "Rest of Ireland"):
        by_rule[area] = {}
        for rule, prices in stratum_rule.items():
            base, last = (median(variants.get((("area", area), y, rule), [])) for y in (BASE_YEAR, years[-1]))
            strata = [k for k in area_strata[area] if (k, BASE_YEAR) in prices]
            index = stratified_index(prices, strata, years[-1])
            rppi_last = rppi.get((RPPI_SERIES[area], years[-1]))
            by_rule[area][rule] = {
                "median_change": None if base is None or last is None else last / base - 1,
                "stratified_change": None if index is None else index / 100 - 1,
                "remaining_gap": None if index is None or rppi_last is None else index - rppi_last}

    # the county ranking in the last year under each rule (same strata as the main rule)
    county_rules: dict = {}
    for rule, prices in stratum_rule.items():
        index = {c: stratified_index(prices, [k for k in strata_of[c] if (k, BASE_YEAR) in prices], years[-1])
                 for c in counties}
        index = {c: v for c, v in index.items() if v is not None}
        if "Dublin" in index:
            county_rules[rule] = {"dublin": index["Dublin"], "rank": 1 + sum(v > index["Dublin"] for v in index.values()),
                                  "counties": len(index), "median": statistics.median(index.values())}

    county_table = {c: block(("county", c), strata_of[c]) for c in counties}
    robust = robustness(sales, merged_set, years)
    # no report figures when the last year has no sales to describe
    report = None
    if all(annual[a][str(years[-1])]["stratified_index"] is not None for a in ("Dublin", "Rest of Ireland")):
        report = report_block(annual, county_table, by_rule, county_rules, merged, years, counts, robust)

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
        "county": county_table,
        "sensitivity": sensitivity,
        "robustness": robust,
        "report": report,
    }


# ------------------------------------------------------------ figures and sentences of the report
def number(value: float, places: int) -> str:
    """Half away from zero with thousands separators, as DAX FORMAT does."""
    q = Decimal(repr(float(value))).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return f"{q:,.{places}f}"


def signed(value: float, percent: bool = False) -> str:
    """The DAX format "+0.0;-0.0;0.0" (or its percentage version)."""
    v = value * 100 if percent else value
    text = number(v, 1).replace(",", "")
    if v > 0:
        text = "+" + text
    return text + ("%" if percent else "")


def pooled_note(merged: list[str], latest: dict, top: str, year: str) -> str | None:
    """Footnote of the county ranking: why the starred counties' places are not findings."""
    if not merged:
        return None
    n = [latest[c]["included"] for c in merged]
    among = sum(v["included"] <= max(n) for v in latest.values())
    first = f", including {top}'s first place under R5b" if top in merged else ""
    return (f"* {', '.join(merged)}: new and second-hand sales are pooled (too few sales of one type in some year). "
            f"All are among the {among} counties with the fewest included sales in {year} "
            f"({number(min(n), 0)} to {number(max(n), 0)}). Do not read their rank as a finding{first}.")


def range_phrase(differences: list[float]) -> str:
    """A difference in points under the three rules, in words: no signs, and both sides if it has both."""
    low, high = min(differences), max(differences)
    if low > 0:
        return f"{number(low, 1)} to {number(high, 1)} above"
    if high < 0:
        return f"{number(-high, 1)} to {number(-low, 1)} below"
    return f"{number(max(-low, 0.0), 1)} below to {number(max(high, 0.0), 1)} above"


def rose_phrase(pairs: list[tuple[float, float]]) -> str:
    """pairs: (Dublin rise, rest rise) under each rule. A direction is stated only if every rule agrees."""
    for word, holds in (("less", all(d < r for d, r in pairs)), ("more", all(d > r for d, r in pairs))):
        if holds:
            return f"Dublin rose {word} than the rest of Ireland under all three bulk-sale rules"
    return "which of Dublin and the rest of Ireland rose more depends on the bulk-sale rule"


def differences(rules: dict, area: str) -> dict[str, str]:
    """mix: mix-adjusted change minus raw median change; rppi: mix-adjusted index minus RPPI."""
    values = rules[area].values()
    return {"mix_range": range_phrase([(v["stratified_change"] - v["median_change"]) * 100 for v in values]),
            "rppi_range": range_phrase([v["remaining_gap"] for v in values])}


def mix_sentence(by_rule: dict, robust: dict, base: int, last: str) -> str:
    """No direction is stated for Dublin when adding VAT to new homes turns it round."""
    def gaps(rules):
        return [v["stratified_change"] - v["median_change"] for v in rules.values()
                if v["stratified_change"] is not None and v["median_change"] is not None]
    registered, vat = gaps(by_rule["Dublin"]), gaps(robust["Dublin"]["vat"])
    turns = bool(registered and vat) and min(registered) > 0 and min(vat) < 0
    start = f"{base} to {last}, range over three bulk-sale rules. Mix-adjusted change against raw median change, "
    rest = differences(by_rule, "Rest of Ireland")["mix_range"]
    if turns:
        return (start + f"in points: rest of Ireland {rest}. In Dublin, which of the two is higher depends on "
                "how VAT on new homes is counted.")
    return start + f"in points: Dublin {differences(by_rule, 'Dublin')['mix_range']}; rest of Ireland {rest}."


def report_block(annual: dict, county: dict, by_rule: dict, county_rules: dict, merged: list[str],
                 years: list[int], counts: dict, robust: dict) -> dict:
    last, base = str(years[-1]), BASE_YEAR
    areas = {}
    for area in ("Dublin", "Rest of Ireland"):
        r = annual[area][last]
        areas[area] = {
            "median": r["median"], "included": r["included"],
            "median_change": None if r["median_index"] is None else r["median_index"] / 100 - 1,
            "stratified_index": r["stratified_index"],
            "stratified_change": None if r["stratified_index"] is None else r["stratified_index"] / 100 - 1,
            # the published index is read against its base (2015 = 100), as in the residual gap
            "rppi_change": None if r["rppi"] is None else r["rppi"] / 100 - 1,
            "mix_effect": r["mix_gap"], "remaining_gap": r["residual_gap"]}

    latest = {c: {"stratified_index": v[last]["stratified_index"], "median": v[last]["median"],
                  "included": v[last]["included"], "label": f"{c} *" if c in merged else c,
                  "colour": DUBLIN_COLOUR if c == "Dublin" else REST_COLOUR} for c, v in county.items()}
    ranked = {c: v["stratified_index"] for c, v in latest.items() if v["stratified_index"] is not None}
    top = max(ranked, key=ranked.get)

    ranks = sorted({v["rank"] for v in county_rules.values()})
    rank_text = (f"rank {ranks[0]} of {len(ranked)} counties under each" if len(ranks) == 1
                 else f"rank {ranks[0]} to {ranks[-1]} of {len(ranked)} counties")

    def county_span(key):
        values = [v[key] for v in county_rules.values()]
        return f"{number(min(values), 1)} to {number(max(values), 1)}"

    def span(area):
        values = [v["stratified_change"] for v in by_rule[area].values()]
        return f"{signed(min(values), True)} to {signed(max(values), True)}"

    series = [v for a in ("Dublin", "Rest of Ireland") for y in years
              for k, v in annual[a][str(y)].items()
              if k in ("median_index", "stratified_index", "rppi") and v is not None]
    d, r = areas["Dublin"], areas["Rest of Ireland"]
    texts = {
        "overview": f"{base} to {last}, mix-adjusted: "
                    + rose_phrase([(by_rule["Dublin"][k]["stratified_change"],
                                    by_rule["Rest of Ireland"][k]["stratified_change"]) for k in by_rule["Dublin"]])
                    + f" (Dublin {span('Dublin')}, rest {span('Rest of Ireland')}). CSO price index (RPPI): "
                    f"{signed(d['rppi_change'], True)} and {signed(r['rppi_change'], True)}.",
        "mix": mix_sentence(by_rule, robust, base, last),
        "counties": f"{last} stratified index ({base} = 100), range over three bulk-sale rules: Dublin "
                    f"{county_span('dublin')}, {rank_text}; median of the counties {county_span('median')}.",
        "pooled_counties": pooled_note(merged, latest, top, last),
        "data": f"{number(counts['reason_in_years']['Included'], 0)} of "
                f"{number(sum(counts['reason_in_years'].values()), 0)} register records from {base}–{last} "
                "enter the price measures. "
                f"Mix-adjusted rise by bulk-sale rule: Dublin {span('Dublin')}, rest {span('Rest of Ireland')}.",
        "pooled": f"New and second-hand sales are pooled in {', '.join(merged)} "
                  "(too few sales of one type in some year).",
    }
    return {"year": int(last), "rules": by_rule, "county_rules": county_rules, "areas": areas, "county": latest, "texts": texts,
            "register_rows": counts["raw"], "duplicates_removed": counts["raw"] - counts["fact_sale"],
            "axis_min": math.floor((min(series) - 10) / 50) * 50, "axis_max": math.ceil(max(series) / 50) * 50}


def source_rows(manifest: dict) -> list[dict]:
    files = {f["path"]: f for f in manifest["files"]}
    rows = []
    for order, (path, name, attribution) in enumerate(SOURCES, 1):
        f = files[path]
        day = dt.date.fromisoformat(f["downloaded_at_utc"][:10])
        rows.append({"sort_order": order, "source": name, "attribution": attribution,
                     "licence": f["licence"].split(" (")[0],
                     "downloaded": f"{day.day} {MONTHS[day.month - 1]} {day.year}"})
    return rows


CARD_FIELDS = (("median_price", "median"), ("median_change", "median_change"),
               ("stratified_change", "stratified_change"), ("rppi_change", "rppi_change"),
               ("mix_effect", "mix_effect"), ("remaining_gap", "remaining_gap"))


def report_tables(E: dict) -> dict[str, list[dict]]:
    """The report's own measures, shaped like script/dax/report_*.dax."""
    R = E["report"]
    cards = {f"{prefix}_{column}": R["areas"][area][key]
             for prefix, area in (("dublin", "Dublin"), ("rest", "Rest of Ireland"))
             for column, key in CARD_FIELDS}
    cards.update(R["texts"])
    cards.update({k: R[k] for k in ("year", "register_rows", "duplicates_removed", "axis_min", "axis_max")})
    return {
        "report_cards": [cards],
        "report_areas": [{"area": a, **v} for a, v in R["areas"].items()],
        "report_county": [{"county": c, **v} for c, v in R["county"].items()],
        "report_series": [{"year": int(y), "dublin_stratified": E["annual"]["Dublin"][y]["stratified_index"],
                           "rest_stratified": E["annual"]["Rest of Ireland"][y]["stratified_index"],
                           "dublin_rppi": E["annual"]["Dublin"][y]["rppi"],
                           "rest_rppi": E["annual"]["Rest of Ireland"][y]["rppi"]} for y in E["annual"]["Dublin"]],
        "report_reasons": [{"exclusion_label": REASON_LABELS.get(k, k), "sales": v}
                           for k, v in E["rows"]["reason_in_years"].items()],
        "report_rules": [{"area": a, **differences(R["rules"], a),
                          **{f"{name}_{rule.lower()}": v[key] for rule, v in rules.items()
                                        for name, key in (("raw", "median_change"), ("adj", "stratified_change"),
                                                          ("gap", "remaining_gap"))}}
                         for a, rules in R["rules"].items()],
        "report_sources": R.get("sources", []),
        **({"tables": [E["tables"]]} if "tables" in E else {}),
    }


def uncovered_measures(report_dir: Path, dax_dir: Path) -> list[str]:
    """Measures that some report file references and no exported query evaluates."""
    used: set[str] = set()

    def walk(node):
        if isinstance(node, dict):
            if isinstance(node.get("Measure"), dict) and "Property" in node["Measure"]:
                used.add(node["Measure"]["Property"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    for f in report_dir.rglob("*.json"):
        walk(json.loads(f.read_text(encoding="utf-8-sig")))
    queried = set()
    for f in dax_dir.glob("*.dax"):
        queried.update(re.findall(r"(?<![\w'\]])\[([^\]]+)\]", f.read_text(encoding="utf-8")))
    return sorted(used - queried)


# ------------------------------------------------------------ comparison with the model
KEYS = {"reasons": ("exclusion_reason",), "totals": (), "by_year": ("year",), "strata": ("stratum",),
        "annual": ("area", "year"), "county": ("county", "year"), "sensitivity": ("area", "year"),
        "report_cards": (), "report_areas": ("area",), "report_county": ("county",), "report_series": ("year",),
        "report_reasons": ("exclusion_label",), "report_rules": ("area",), "report_sources": ("sort_order",),
        "tables": ()}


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
        **report_tables(E),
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


def injected_errors() -> dict:
    """Errors a correct comparison must catch, by name."""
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

    return {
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
        "card value + 1": first_number("report_cards", "dublin_median_price"),
        "subtitle changed": lambda x: x["report_cards"][0].update(overview="changed"),
        "county colour changed": lambda x: x["report_county"][0].update(colour="#000000"),
        "series value + 1": first_number("report_series", "dublin_stratified"),
        "area figure + 1": first_number("report_areas", "median"),
        "rules table changed": lambda x: x["report_rules"][0].update(mix_range="changed"),
        "reason count + 1": first_number("report_reasons", "sales"),
        "source row changed": lambda x: x["report_sources"][0].update(downloaded="changed"),
        "row count of a table + 1": first_number("tables", "dim_date"),
    }


def self_test(E: dict, export: dict) -> list[str]:
    """Inject errors into a copy of a passing export; return those the comparison misses."""
    missed = []
    for name, change in injected_errors().items():
        bad = copy.deepcopy(export)
        change(bad)
        if not compare(E, bad)[0]:
            missed.append(name)
    return missed


def run_compare(export: bool) -> int:
    E = json.loads(EXPECTED.read_text(encoding="utf-8"))
    stale = [p for p, h in E["meta"]["inputs"].items() if not (ROOT / p).exists() or input_hash(ROOT / p) != h]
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
        # remember which model definition was exported
        text = EXPORT.read_text(encoding="utf-8-sig").rstrip()
        EXPORT.write_bytes((text[:-1] + f',\n"model":"{model_hash(MODEL_DIR)}"}}\n').encode("utf-8"))
    result = json.loads(EXPORT.read_text(encoding="utf-8-sig"))
    diffs, n = compare(E, result)
    for d in diffs[:40]:
        print(f"[FAIL] {d}")
    print(f"{n:,} values compared, {len(diffs)} differences")
    if diffs:
        return 1
    uncovered = uncovered_measures(REPORT_DIR, DAX_DIR)
    if uncovered:
        print(f"[FAIL] measures used by the report that no query checks: {uncovered}")
        return 1
    missed = self_test(E, result)
    if missed:
        print(f"[FAIL] injected errors not detected: {missed}")
        return 1
    print(f"[OK]   model matches docs/expected_metrics.json; {len(injected_errors())} injected errors all detected; "
          "every measure the report uses is checked")
    return 0


# ------------------------------------------------------------ figures of the READMEs
# Every result figure in README.md and README.es.md sits in a block
#   <!-- figures:NAME -->  ...  <!-- /figures:NAME -->
# generated here from the expected values and the manifest. Outside the blocks the only numbers
# allowed are the definitions and versions in README_CONSTANTS.
READMES = {"en": ROOT / "README.md", "es": ROOT / "README.es.md"}
BLOCKS = ("results", "counties", "records", "rules", "chance", "robustness", "sensitivity", "sources", "tables", "validation")
MODEL_DIR = ROOT / "powerbi" / "ireland-housing.SemanticModel" / "definition"
TABLE_TEXT = {  # table of the model -> what it holds (English, Spanish)
    "fact_sale": ("One register record after the two duplicate rules, with its exclusion reason",
                  "Un registro del PPR tras las dos reglas de duplicados, con su motivo de exclusión"),
    "fact_rppi": ("Monthly CSO price index values by series", "Valores mensuales del índice de la CSO por serie"),
    "fact_cso_transactions": ("CSO transactions by year, county, dwelling status and type of sale",
                              "Transacciones de la CSO por año, condado, estado de la vivienda y tipo de venta"),
    "dim_date": ("Calendar", "Calendario"),
    "dim_geography": ("County and area (Dublin or the rest)", "Condado y zona (Dublín o el resto)"),
    "dim_property": ("New or second-hand", "Nueva o segunda mano"),
    "dim_rppi_series": ("Series of the price index", "Series del índice de precios"),
    "dim_source": ("Sources, licences and download dates, read from the manifest",
                   "Fuentes, licencias y fechas de descarga, leídas del manifiesto"),
}


def count_measures() -> int:
    return sum(len(re.findall(r"(?m)^\s+measure ", p.read_text(encoding="utf-8")))
               for p in (MODEL_DIR / "tables").glob("*.tmdl"))
BLOCK = re.compile(r"<!-- figures:(\w+) -->\n(.*?)<!-- /figures:\1 -->", re.S)
README_CONSTANTS = {
    "2010": "first year of the register",
    "2015": "base year (definition 2)",
    "2025": "last full year (definition 2)",
    "2026": "partial year left out",
    "100": "index base",
    "1": "step or version",
    "2": "R5 group size and number of areas",
    "3": "R5b group size (definition 3)",
    "30": "smallest stratum (definition 12)",
    "31": "last day of the model calendar (31 December)",
    "25000": "price floor (definition 4)",
    "4.0": "CC BY 4.0",
    "256": "SHA-256",
    "4": "day of the download and test date",
    "5": "step number",
    "2.160.1151.0": "Power BI Desktop version used",
    "350": "disk space measured, MB",
    "165": "virtual environment, MB",
    "24.0": "pip version",
    "12": "Power BI data cache, MB",
    "3.11": "Python version used",
    "3.11.9": "Python version used",
    "11": "Windows version used",
}
SPANISH_MONTHS = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
                  "octubre", "noviembre", "diciembre")


def localise(text: str, lang: str) -> str:
    """An English-formatted number in the README's language."""
    return text if lang == "en" else text.translate(str.maketrans(",.", ".,"))


def readme_blocks(E: dict, manifest: dict, lang: str) -> dict[str, str]:
    es = lang == "es"
    R, rows = E["report"], E["rows"]
    d, r = R["areas"]["Dublin"], R["areas"]["Rest of Ireland"]
    last, base = str(R["year"]), BASE_YEAR

    def n(value, places=0):
        return localise(number(value, places), lang)

    def eur(value):
        return f"{n(value)} €" if es else f"€{n(value)}"

    def pct(value):
        return localise(signed(value, True)[:-1], lang) + (" %" if es else "%")

    def pts(value):
        return localise(signed(value), lang)

    def table(header, body):
        lines = [header, ["---"] * len(header), *body]
        return "".join("| " + " | ".join(row) + " |\n" for row in lines)

    area = ["", "Dublín" if es else "Dublin", "Resto de Irlanda" if es else "Rest of Ireland"]
    keys = ("Dublin", "Rest of Ireland")

    def rise(key, name):
        """The main rule's rise, with the range over the three rules."""
        values = [v[name] for v in R["rules"][key].values()]
        link = "a" if es else "to"
        return f"{pct(R['areas'][key][name])} ({pct(min(values))} {link} {pct(max(values))})"

    def words(phrase):
        """range_phrase() in the README's language."""
        if not es:
            return phrase
        numbers = [localise(x, lang) for x in re.findall(r"[0-9][0-9,]*\.[0-9]", phrase)]
        if " below to " in phrase:
            return f"de {numbers[0]} por debajo a {numbers[1]} por encima"
        side = "encima" if phrase.endswith("above") else "debajo"
        return f"de {numbers[0]} a {numbers[1]} por {side}"

    gaps = {k: differences(R["rules"], k) for k in keys}
    labels = ([f"Mediana de precio, {last} (R5b)", f"Subida de la mediana bruta, {base}–{last}",
               "Subida del índice estratificado (mezcla fija)", "Subida del RPPI de la CSO",
               "Estratificado frente a mediana bruta (puntos)", "Estratificado frente a RPPI (puntos)"] if es else
              [f"Median price, {last} (R5b)", f"Raw median rise, {base}–{last}", "Mix-adjusted (stratified) rise",
               "CSO RPPI rise", "Mix-adjusted against raw median (points)", "Mix-adjusted against RPPI (points)"])
    columns = [[eur(R["areas"][k]["median"]), rise(k, "median_change"), rise(k, "stratified_change"),
                pct(R["areas"][k]["rppi_change"]), words(gaps[k]["mix_range"]), words(gaps[k]["rppi_range"])]
               for k in keys]
    blocks = {"results": table(area, [list(row) for row in zip(labels, *columns)])}

    county = R["county"]
    ranked = {c: v["stratified_index"] for c, v in county.items()}
    rank = 1 + sum(v > ranked["Dublin"] for v in ranked.values())
    merged = E["strata"]["merged_counties"]
    pooled_n = [county[c]["included"] for c in merged]
    among = sum(v["included"] <= max(pooled_n) for v in county.values())
    names = ", ".join(merged)
    top = max(ranked, key=ranked.get)
    by_rule = R["county_rules"].values()
    ranks = sorted({v["rank"] for v in by_rule})

    def span(key):
        return (n(min(v[key] for v in by_rule), 1), n(max(v[key] for v in by_rule), 1))

    low, high = span("dublin")
    mid_low, mid_high = span("median")
    if es:
        place = (f"puesto {ranks[0]} de {len(ranked)} condados con las tres" if len(ranks) == 1
                 else f"puesto {ranks[0]} a {ranks[-1]} de {len(ranked)} condados")
        text = (f"En el índice estratificado de {last} ({base} = 100), con las tres reglas de bloque, Dublín está "
                f"entre {low} y {high}, {place}; la mediana de los condados va de {mid_low} a {mid_high}.\n")
        if merged:
            first = f", incluido el primer puesto de {top} con R5b" if top in merged else ""
            text += (f"En {names} la vivienda nueva y la de segunda mano van juntas (demasiado pocas ventas de un tipo "
                     f"en algún año); están entre los {among} condados con menos ventas incluidas en {last} "
                     f"(de {n(min(pooled_n))} a {n(max(pooled_n))}). Su puesto no debe leerse como un hallazgo{first}.\n")
    else:
        place = (f"rank {ranks[0]} of {len(ranked)} counties under each" if len(ranks) == 1
                 else f"rank {ranks[0]} to {ranks[-1]} of {len(ranked)} counties")
        text = (f"In the {last} stratified index ({base} = 100), over the three bulk-sale rules, Dublin stands "
                f"between {low} and {high}, {place}; the median of the counties runs from {mid_low} to {mid_high}.\n")
        if merged:
            first = f", including {top}'s first place under R5b" if top in merged else ""
            text += (f"In {names} new and second-hand sales are pooled (too few sales of one type in some year); they "
                     f"are among the {among} counties with the fewest included sales in {last} "
                     f"({n(min(pooled_n))} to {n(max(pooled_n))}). Do not read their rank as a finding{first}.\n")
    blocks["counties"] = text

    in_years = rows["reason_in_years"]
    items = [(rows["raw"], "rows in the downloaded register file", "filas en el fichero descargado del registro"),
             (rows["raw"] - rows["fact_sale"], "duplicate rows removed (R3 and R3b)",
              "filas duplicadas eliminadas (R3 y R3b)"),
             (rows["fact_sale"], "records in the model", "registros en el modelo"),
             (rows["reason_all_years"]["Included"], "of them enter the price measures (all years)",
              "de ellos entran en las medidas de precio (todos los años)"),
             (sum(in_years.values()), f"records dated {base}–{last}", f"registros con fecha {base}–{last}"),
             (in_years["Included"], "of them enter the price measures", "de ellos entran en las medidas de precio")]
    blocks["records"] = "".join(f"- {n(value)} {es_text if es else en_text}\n" for value, en_text, es_text in items)

    removed = rows["reason_all_years"]
    floor = eur(PRICE_FLOOR)
    rules = [("R3", "Identical in every column: one kept", "Idénticas en todas las columnas: se deja una",
              rows["removed_R3"]),
             ("R3b", "Same date, county, price and normalised address: one kept",
              "Misma fecha, condado, precio y dirección normalizada: se deja una", rows["removed_R3b"]),
             ("R4", "Marked Not Full Market Price", "Marcada Not Full Market Price",
              removed["Not full market price"]),
             ("R5b", f"Same date, price and county in groups of {BULK_MIN} or more rows with different addresses",
              f"Misma fecha, precio y condado en grupos de {BULK_MIN} o más filas con direcciones distintas",
              removed["Bulk sale (R5b)"]),
             ("R6c", f"Price below {floor}", f"Precio inferior a {floor}", removed["Below EUR 25,000"])]
    blocks["rules"] = table(
        ["Regla", "Criterio", "Filas (aplicadas en este orden)"] if es else
        ["Rule", "Criterion", "Rows (applied in this order)"],
        [[code, es_text if es else en_text, n(value)] for code, en_text, es_text, value in rules])

    chance = E["chance"]
    shares = chance_shares(chance)

    def share(key):
        low, high = (f"{value:.0f}" for value in shares[key])
        return f"entre el {low} % y el {high} %" if es else f"{low}% to {high}%"

    seen = chance["observed"]
    chance_rows = [
        ["Grupos de exactamente 2, ambos precios redondos" if es else "Groups of exactly 2, both prices round",
         "round_pairs"],
        ["Grupos de exactamente 2, ningún precio redondo" if es else "Groups of exactly 2, neither price round",
         "not_round_pairs"],
        ["Grupos de exactamente 2" if es else "Groups of exactly 2", "pairs"],
        ["Grupos de exactamente 3" if es else "Groups of exactly 3", "groups_of_3"],
        ["Filas en grupos de 3 o más" if es else "Rows in groups of 3 or more", "rows_3plus"]]
    blocks["chance"] = table(
        ["Mismo día, precio y condado", "En los datos", "Esperable por azar"] if es else
        ["Same date, price and county", "In the data", "Expected by chance"],
        [[label, n(seen[key]), share(key)] for label, key in chance_rows])

    robust = E["robustness"]

    def gap_words(values):
        return words(range_phrase([x * 100 for x in values]))

    def point_words(value):
        side = ("por encima" if value > 0 else "por debajo") if es else ("above" if value > 0 else "below")
        return f"{n(abs(value) * 100, 1)} {side}"

    def share_of(value):
        return n(value, 1) + (" %" if es else "%")

    lines = [[], [], [], [], [], [], []]
    for key in keys:
        x = robust[key]
        main = R["areas"][key]["median_change"]
        cells = (
            gap_words([v["stratified_change"] - v["median_change"] for v in R["rules"][key].values()]),
            gap_words([v["stratified_change"] - v["median_change"] for v in x["vat"].values()]),
            point_words(x["value_weighted_change"] - main),
            pct(x["vat"]["R5b"]["median_change"]),
            pct(x["value_weighted_change"]),
            share_of(x["bulk_share"]["New"]), share_of(x["bulk_share"]["Second-hand"]))
        for line, cell in zip(lines, cells):
            line.append(cell)
    names = (["Estratificado frente a mediana bruta, precios del registro (puntos, tres reglas)",
              "Lo mismo con un 13,5 % de IVA sumado a la vivienda nueva (tres reglas)",
              "Lo mismo con estratos ponderados por valor, precios del registro (R5b)",
              "Subida de la mediana bruta con IVA sumado (R5b)",
              "Subida del estratificado con ponderación por valor (R5b)",
              f"Parte de la vivienda nueva que R5b deja fuera, {base}–{last}",
              f"Parte de la de segunda mano que R5b deja fuera, {base}–{last}"] if es else
             ["Mix-adjusted against raw median, register prices (points, three rules)",
              "The same with 13.5% VAT added to new homes (three rules)",
              "The same with strata weighted by value, register prices (R5b)",
              "Raw median rise with VAT added (R5b)",
              "Mix-adjusted rise with value weights (R5b)",
              f"Share of new homes that R5b leaves out, {base}–{last}",
              f"Share of second-hand homes that R5b leaves out, {base}–{last}"])
    blocks["robustness"] = table(area, [[name, *line] for name, line in zip(names, lines)])

    count = E["strata"]["count"]
    spread = {}
    for y in YEARS:
        v = E["sensitivity"]["Dublin"].get(str(y))
        if v:
            medians = [x["median"] for x in v.values()]
            spread[y] = max(medians) / min(medians) - 1
    worst = max(spread, key=lambda y: (spread[y], y))
    s = E["sensitivity"]["Dublin"][str(worst)]
    largest = localise(number(spread[worst] * 100, 1), lang) + (" %" if es else "%")
    names_by_rule = (("none", "Sin regla de bloques" if es else "No bulk-sale rule"),
                     ("R5b", "R5b (usada)" if es else "R5b (used)"), ("R5", "R5"))
    rule_rows = []
    for area_key, area_name in zip(("Dublin", "Rest of Ireland"), area[1:]):
        for rule, rule_name in names_by_rule:
            v = R["rules"][area_key][rule]
            rule_rows.append([area_name, rule_name, pct(v["median_change"]), pct(v["stratified_change"])])
    rule_table = table(
        ["Zona", "Regla", f"Mediana bruta, {base}–{last}", "Estratificado"] if es else
        ["Area", "Rule", f"Raw median, {base}–{last}", "Mix-adjusted"], rule_rows)
    blocks["sensitivity"] = rule_table + "\n" + (
        (f"El índice estratificado usa {count['Ireland']} estratos: {count['Dublin']} en Dublín y "
         f"{count['Rest of Ireland']} en el resto.\nEn Dublín, las medianas con las tres reglas de bloque difieren "
         f"como mucho un {largest}, en {worst}: {eur(s['none']['median'])} sin regla, {eur(s['R5b']['median'])} con "
         f"R5b y {eur(s['R5']['median'])} con R5.\n") if es else
        (f"The stratified index uses {count['Ireland']} strata: {count['Dublin']} in Dublin and "
         f"{count['Rest of Ireland']} in the rest.\nIn Dublin the medians under the three bulk-sale rules differ by "
         f"at most {largest}, in {worst}: {eur(s['none']['median'])} with no rule, {eur(s['R5b']['median'])} with "
         f"R5b and {eur(s['R5']['median'])} with R5.\n"))

    body = []
    for f in manifest["files"]:
        table_name = f["source"].removeprefix("CSO ")
        label = f["path"].rsplit("/", 1)[-1] if f["source"] == "PPR" else f"CSO {table_name}"
        if f["url"] is None:        # the CSV inside the PPR zip
            origin = "dentro de PPR-ALL.zip" if es else "inside PPR-ALL.zip"
        else:
            origin = f"[{'enlace' if es else 'link'}]({f['url'].replace('$', '%24')})"
        body.append([label, origin,
                     f["licence"].split(" (")[0], f["downloaded_at_utc"][:10], f"`{f['sha256']}`"])
    blocks["sources"] = table(
        ["Fichero", "Origen", "Licencia", "Fecha de descarga", "sha256"] if es else
        ["File", "From", "Licence", "Downloaded", "sha256"], body)

    rows_by_table = E.get("tables", {})
    measures = count_measures()
    blocks["tables"] = table(
        ["Tabla", "Filas", "Contenido"] if es else ["Table", "Rows", "Content"],
        [[f"`{name}`", n(value), TABLE_TEXT[name][1 if es else 0]] for name, value in rows_by_table.items()]) + (
        f"\nEl modelo tiene {measures} medidas DAX.\n" if es else f"\nThe model has {measures} DAX measures.\n")

    values = compare(E, expected_tables(E))[1]
    blocks["validation"] = (
        (f"`verify.py compare` compara {n(values)} valores del modelo con los calculados desde los datos brutos "
         f"(0 diferencias en la última exportación, `docs/model_export.json`) y comprueba que detecta "
         f"{len(injected_errors())} errores introducidos a propósito.\n") if es else
        (f"`verify.py compare` compares {n(values)} values from the model with the ones computed from the raw data "
         f"(0 differences in the last export, `docs/model_export.json`) and checks that it detects "
         f"{len(injected_errors())} errors injected on purpose.\n"))
    return blocks


def prose(text: str) -> str:
    """The README without figure blocks, code, links and markup: what is left must hold no result figure."""
    text = BLOCK.sub(" ", text)
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", " ", text)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"\]\([^)]*\)", "] ", text)
    text = re.sub(r"https?://\S+", " ", text)
    return re.sub(r"(?m)^\s*(?:#+\s*|\*\*)?\d+\.\s", " ", text)


def loose_numbers(text: str, lang: str) -> list[str]:
    """Numbers written in the prose, normalised to the English form (no thousands separators)."""
    found = []
    for token in re.findall(r"(?<![A-Za-z_\d.,])\d+(?:[.,]\d+)*(?![A-Za-z_\d])", prose(text)):
        if re.fullmatch(r"\d+(?:\.\d+){2,3}|3\.11|4\.0|24\.0", token):      # versions: the same in both
            found.append(token)
        else:
            found.append(token.replace("." if lang == "es" else ",", "").replace(",", "."))
    return found


def check_readmes(texts: dict[str, str], E: dict, manifest: dict) -> list[str]:
    problems = []
    outline = {}
    for lang, text in texts.items():
        text = text.replace("\r\n", "\n")
        blocks = readme_blocks(E, manifest, lang)
        found = BLOCK.findall(text)
        names = [name for name, _ in found]
        if sorted(names) != sorted(BLOCKS):
            problems.append(f"{lang}: figure blocks are {names}, expected one each of {list(BLOCKS)}")
        for name, body in found:
            if name in blocks and body != blocks[name]:
                problems.append(f"{lang}: block {name} differs from the expected values")
        for token in loose_numbers(text, lang):
            if token not in README_CONSTANTS:
                problems.append(f"{lang}: number {token} outside the figure blocks is not a known definition")
        outline[lang] = {
            "headings": [len(m) for m in re.findall(r"(?m)^(#+) ", re.sub(r"```.*?```", "", text, flags=re.S))],
            "blocks": names,
            "images": re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text),
            # ```text blocks (the repository tree) are translated: only their number has to match
            "code": [c for c in re.findall(r"```.*?```", text, flags=re.S) if not c.startswith("```text")],
            "text blocks": text.count("```text"),
            "urls": sorted(set(re.findall(r"https?://[^\s)>\]]+", BLOCK.sub("", text)))),
            "numbers": sorted(Counter(loose_numbers(text, lang)).items()),
        }
    for part in outline["en"]:
        if outline["en"][part] != outline["es"][part]:
            problems.append(f"the two READMEs differ in {part}")
    return problems


def run_readme(write: bool) -> int:
    E = json.loads(EXPECTED.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    texts = {lang: path.read_text(encoding="utf-8") for lang, path in READMES.items()}
    if write:
        for lang, path in READMES.items():
            blocks = readme_blocks(E, manifest, lang)
            texts[lang] = BLOCK.sub(lambda m: f"<!-- figures:{m[1]} -->\n{blocks[m[1]]}<!-- /figures:{m[1]} -->",
                                    texts[lang])
            path.write_text(texts[lang], encoding="utf-8", newline="\n")
    problems = check_readmes(texts, E, manifest)
    summary = json.loads(SUMMARY.read_text(encoding="utf-8")) if SUMMARY.exists() else {}
    problems += chance_agreement(E["chance"], summary.get("chance"))
    problems += robustness_agreement(E["robustness"], summary.get("robustness"))
    problems += rules_agreement(E["rows"], summary.get("rule_sequential"))
    export = json.loads(EXPORT.read_text(encoding="utf-8-sig"))
    if export.get("model") != model_hash(MODEL_DIR):
        problems.append("the model definition is not the one of the last export: run verify.py compare")
    diffs, _ = compare(E, export)
    if diffs:
        problems.append(f"the last model export has {len(diffs)} differences with the expected values")
    for p in problems:
        print(f"[FAIL] {p}")
    if not problems:
        print("[OK]   README.md and README.es.md: figures match docs/expected_metrics.json and data/manifest.json")
    return 1 if problems else 0


# ------------------------------------------------------------ fixed texts of the report
# Result figures come from measures (compared above). What is written by hand in the report is the
# footer, which must be exactly footer_paragraphs() on every page, and definitions.
REPORT_CONSTANTS = {
    "2015": "base year (definition 2)",
    "2025": "last full year (definition 2)",
    "2026": "partial year left out",
    "100": "index base",
    "2": "R5 group size",
    "3": "R5b group size (definition 3)",
    "25000": "price floor (definition 4)",
}
NUMBER_WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


def footer_paragraphs(manifest: dict) -> list[str]:
    """The footer of every report page. The download dates are the manifest's."""
    files = {f["path"]: f for f in manifest["files"]}

    def day(path):
        d = dt.date.fromisoformat(files[path]["downloaded_at_utc"][:10])
        return f"{d.day} {MONTHS[d.month - 1]} {d.year}"

    cso = sorted({day("data/ref/HPM09.json"), day("data/ref/HPA02.json")})
    return [
        f"Sources: Residential Property Price Register, \u00a9 Property Services Regulatory Authority (PSRA), "
        f"downloaded {day('data/raw/PPR-ALL.zip')}, re-used under the PSRA's terms "
        "(psr.ie/re-use-of-public-sector-information). Central Statistics Office tables HPM09 and HPA02, "
        f"\u00a9 Government of Ireland, CC BY 4.0 (creativecommons.org/licenses/by/4.0), downloaded {' and '.join(cso)}.",
        "Changes to the register: repeated records removed (identical rows; same date, county, price and "
        "normalised address); sales marked Not Full Market Price, probable bulk sales (R5b) and prices below "
        f"\u20ac{PRICE_FLOOR:,} left out of the price measures; medians and a fixed-mix index computed.",
        "Changes to the CSO tables: converted from JSON-stat to CSV; monthly RPPI values averaged by year. "
        "Independent analysis, not endorsed by the PSRA or the CSO. Own calculations, not official statistics.",
    ]


def _literals(node) -> list[str]:
    """Every literal string under a JSON node of the report definition."""
    found = []
    if isinstance(node, dict):
        value = node.get("Value")
        if isinstance(value, str) and len(value) > 1 and value.startswith("'") and value.endswith("'"):
            found.append(value[1:-1].replace("''", "'"))
        for child in node.values():
            found += _literals(child)
    elif isinstance(node, list):
        for child in node:
            found += _literals(child)
    return found


def report_texts(report_dir: Path) -> dict[str, list[tuple[list[str], list[str]]]]:
    """page -> one (textbox paragraphs, other texts) pair per visual."""
    pages = {}
    for page in sorted((report_dir / "definition" / "pages").iterdir()):
        if not (page / "page.json").exists():
            continue
        name = json.loads((page / "page.json").read_text(encoding="utf-8"))["displayName"]
        visuals = []
        for path in sorted(page.glob("visuals/*/visual.json")):
            visual = json.loads(path.read_text(encoding="utf-8"))["visual"]
            paragraphs = ["".join(run["value"] for run in paragraph["textRuns"])
                          for item in visual.get("objects", {}).get("general", [])
                          for paragraph in item.get("properties", {}).get("paragraphs", [])]
            other = _literals(visual.get("visualContainerObjects", {}))
            other += [x["displayName"] for role in visual.get("query", {}).get("queryState", {}).values()
                      for x in role["projections"] if "displayName" in x]
            for item in visual.get("objects", {}).get("valueAxis", []):
                other += _literals(item.get("properties", {}).get("titleText", {}))
            visuals.append((paragraphs, other))
        pages[name] = visuals
    return pages


def check_report(report_dir: Path, manifest: dict, pooled: int) -> list[str]:
    problems = []
    footer = footer_paragraphs(manifest)
    for page, visuals in report_texts(report_dir).items():
        if sum(paragraphs == footer for paragraphs, _ in visuals) != 1:
            problems.append(f"page '{page}': the footer is missing or differs from footer_paragraphs()")
        for paragraphs, other in visuals:
            texts = [t for t in other if not re.fullmatch(r"#[0-9A-Fa-f]{6}", t)] + [page]
            texts += [] if paragraphs == footer else paragraphs
            for text in texts:
                clean = re.sub(r"CC BY 4\.0", " ", text)
                for token in re.findall(r"(?<![A-Za-z_\d.,])\d+(?:[.,]\d+)*(?![A-Za-z_\d])", clean):
                    if token.replace(",", "") not in REPORT_CONSTANTS:
                        problems.append(f"page '{page}': number {token} is written by hand: {text[:60]!r}")
                for word in re.findall(r"\b(\w+) starred counties", text):
                    if word.lower() != NUMBER_WORDS[pooled]:
                        problems.append(f"page '{page}': '{word} starred counties', but {pooled} are pooled")
    return sorted(set(problems))


def run_report() -> int:
    E = json.loads(EXPECTED.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    problems = check_report(REPORT_DIR, manifest, len(E["strata"]["merged_counties"]))
    for p in problems:
        print(f"[FAIL] {p}")
    if not problems:
        print("[OK]   report texts: footer on every page matches the manifest; no figure written by hand")
    return 1 if problems else 0


# ------------------------------------------------------------ command line
def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def input_hash(path: Path) -> str:
    """sha256 of an input of expected_metrics.json. The manifest is text that git may check out with
    other line endings, so its CR LF pairs count as LF; the data files are hashed as they are."""
    if path.suffix == ".json" and path.name != "HPM09.json":
        return hashlib.sha256(path.read_bytes().replace(bytes([13, 10]), bytes([10]))).hexdigest()
    return sha256(path)


def write_expected() -> int:
    hpm09 = json.loads(HPM09.read_text(encoding="utf-8"))
    result = compute(read_register(PPR_CSV), hpm09)
    result["chance"] = chance_groups(build_sales(read_register(PPR_CSV))[0])
    result["tables"] = table_rows(result["rows"]["fact_sale"], hpm09,
                                  json.loads(HPA02.read_text(encoding="utf-8-sig")))
    result["report"]["sources"] = source_rows(json.loads(MANIFEST.read_text(encoding="utf-8")))
    meta = {"script": "script/verify.py expected",
            "inputs": {p.relative_to(ROOT).as_posix(): input_hash(p) for p in (PPR_CSV, HPM09, HPA02, MANIFEST)},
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
    ap.add_argument("command", choices=["expected", "compare", "report", "readme"])
    ap.add_argument("--no-export", action="store_true", help="compare the last export again")
    ap.add_argument("--write", action="store_true", help="readme: rewrite the figure blocks first")
    args = ap.parse_args(argv)
    if args.command == "report":
        return run_report()
    if args.command == "readme":
        return run_readme(args.write)
    return write_expected() if args.command == "expected" else run_compare(not args.no_export)


if __name__ == "__main__":
    sys.exit(main())

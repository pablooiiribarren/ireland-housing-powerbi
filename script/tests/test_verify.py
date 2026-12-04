#!/usr/bin/env python3
"""Tests of script/verify.py on a tiny hand-made register (no real data).

Every expected value was worked out by hand before verify.py existed.
Run: python script/tests/test_verify.py
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import synthetic as syn  # noqa: E402

try:
    import verify
except ImportError:
    verify = None

results: list[tuple[str, bool, str]] = []


def check(name: str, cond, detail: str = "") -> None:
    results.append((name, bool(cond), str(detail)))


def close(a, b) -> bool:
    return a is not None and b is not None and abs(a - b) < 1e-6


# ---------------------------------------------------------------- fixture
def register() -> list[list[str]]:
    rows, day = [], {}

    def add(year, county, price_k, new=False, date=None, address=None, nfmp="No"):
        day[year] = day.get(year, 0) + 1
        n = len(rows) + 1
        date = date or (dt.date(year, 1, 1) + dt.timedelta(days=day[year])).strftime("%d/%m/%Y")
        rows.append(syn._row(date, address or f"{n} Road {county}", county, price_k * 1000, nfmp,
                             syn.NEW if new else syn.SECOND))
        return rows[-1]

    first = add(2015, "Dublin", 100)
    add(2015, "Dublin", 200); add(2015, "Dublin", 300)
    add(2015, "Dublin", 400, True); add(2015, "Dublin", 600, True)
    add(2016, "Dublin", 240); add(2016, "Dublin", 240)
    add(2016, "Dublin", 500, True, date="01/06/2016"); add(2016, "Dublin", 500, True, date="01/06/2016")  # pair
    add(2016, "Dublin", 500, True)
    add(2015, "Cork", 100); add(2015, "Cork", 100); add(2015, "Cork", 200, True)
    near = add(2016, "Cork", 150); add(2016, "Cork", 150)
    add(2016, "Cork", 150, True); add(2016, "Cork", 150, True)
    add(2015, "Galway", 200); add(2015, "Galway", 200); add(2015, "Galway", 300, True); add(2015, "Galway", 300, True)
    add(2016, "Galway", 220); add(2016, "Galway", 220); add(2016, "Galway", 330, True); add(2016, "Galway", 330, True)
    add(2015, "Dublin", 900, nfmp="Yes")                      # R4
    add(2016, "Cork", 20)                                     # R6c
    for k in range(3):                                        # R5b group of 3
        add(2016, "Galway", 111, date="02/06/2016")
    rows.append(list(first))                                  # R3 exact duplicate
    dup = list(near); dup[1] = dup[1].upper() + "."           # R3b near duplicate
    rows.append(dup)
    return rows


def rppi_doc() -> dict:
    series = [("-", "National - all residential properties"), ("05", "Dublin - all residential properties"),
              ("03", "National excluding Dublin - all residential properties")]
    months = [(f"{y}{m:02d}", f"{y} {m}") for y in (2015, 2016, 2017) for m in range(1, 13)]

    def value(lab, code):
        year, month = int(code["Month"][:4]), int(code["Month"][4:])
        if lab["Statistic"] != "Residential Property Price Index":
            return -1.0
        if year == 2015:
            return 100.0
        if year == 2017 and month == 12:  # incomplete year
            return None
        return {"Dublin - all residential properties": 100.0 + month,
                "National excluding Dublin - all residential properties": 110.0,
                "National - all residential properties": 108.0}[lab["Type of Residential Property"]]

    return syn.jsonstat("RPPI", [
        ("STATISTIC", "Statistic", [("C01", "Residential Property Price Index"), ("C02", "Percentage Change")]),
        ("TLIST(M1)", "Month", months),
        ("C1", "Type of Residential Property", series),
    ], value, time_dim="TLIST(M1)")


EXPECTED_ROWS = {"raw": 32, "removed_R3": 1, "removed_R3b": 1, "fact_sale": 30}
EXPECTED_REASONS = {"Included": 25, "Not full market price": 1, "Bulk sale (R5b)": 3, "Below EUR 25,000": 1}
EXPECTED_FLAGS = {"is_nfmp": 1, "is_bulk_r5b": 3, "is_bulk_r5": 5, "is_below_25k": 1}
# area: year: sales, included, median, median index, stratified index, rppi
EXPECTED_ANNUAL = {
    "Dublin": {"2015": (6, 5, 300_000, 100.0, 100.0, 100.0),
               "2016": (5, 5, 500_000, 500 / 300 * 100, 112.0, 106.5)},
    "Rest of Ireland": {"2015": (7, 7, 200_000, 100.0, 100.0, 100.0),
                        "2016": (12, 8, 185_000, 92.5, 8.9 / 7 * 100, 110.0)},
}
# area, year, rule: (n, median)
EXPECTED_SENS = {("Dublin", "2016", "none"): (5, 500_000), ("Dublin", "2016", "R5b"): (5, 500_000),
                 ("Dublin", "2016", "R5"): (3, 240_000),
                 ("Rest of Ireland", "2016", "none"): (11, 150_000),
                 ("Rest of Ireland", "2016", "R5b"): (8, 185_000),
                 ("Rest of Ireland", "2016", "R5"): (8, 185_000)}


def part1() -> dict:
    E = verify.compute(register(), rppi_doc(), years=[2015, 2016], min_n=2)
    got = {k: E["rows"][k] for k in EXPECTED_ROWS}
    check("rows per rule", got == EXPECTED_ROWS, got)
    check("exclusion reasons", E["rows"]["reason_all_years"] == EXPECTED_REASONS, E["rows"]["reason_all_years"])
    check("flags", E["rows"]["flags"] == EXPECTED_FLAGS, E["rows"]["flags"])
    check("merged county: Cork only (1 new sale in 2015 < 2)", E["strata"]["merged_counties"] == ["Cork"],
          E["strata"]["merged_counties"])
    for area, years in EXPECTED_ANNUAL.items():
        for y, (sales, inc, med, mi, si, rppi) in years.items():
            r = E["annual"][area][y]
            check(f"{area} {y}: counts", (r["sales"], r["included"]) == (sales, inc), r)
            check(f"{area} {y}: median", close(r["median"], med), r["median"])
            check(f"{area} {y}: median index", close(r["median_index"], mi), r["median_index"])
            check(f"{area} {y}: stratified index", close(r["stratified_index"], si), r["stratified_index"])
            check(f"{area} {y}: RPPI annual mean", close(r["rppi"], rppi), r["rppi"])
    d = E["annual"]["Dublin"]["2016"]
    check("gaps", close(d["mix_gap"], 500 / 300 * 100 - 112) and close(d["residual_gap"], 5.5), d)
    for (area, y, rule), (n, med) in EXPECTED_SENS.items():
        r = E["sensitivity"][area][y][rule]
        check(f"sensitivity {area} {y} {rule}", (r["n"], r["median"]) == (n, med), r)
    check("county table: Cork merged index 2016", close(E["county"]["Cork"]["2016"]["stratified_index"], 150.0),
          E["county"]["Cork"]["2016"])
    inc = verify.compute(register(), rppi_doc(), years=[2015, 2016, 2017], min_n=0)
    check("RPPI: incomplete year is missing", inc["annual"]["Dublin"]["2017"]["rppi"] is None,
          inc["annual"]["Dublin"]["2017"]["rppi"])
    check("year without sales: no index", inc["annual"]["Dublin"]["2017"]["stratified_index"] is None)
    pair = [syn._row("09/02/2016", "4 Fir Road", "Cork", 210_000),
            syn._row("09/02/2016", "4 FIR ROAD.", "Cork", 210_000, "Yes")]
    for order, name in ((pair, "second copy"), (pair[::-1], "first copy")):
        kept, _ = verify.build_sales(order)
        check(f"near-duplicate: flagged {name} is the one kept", [s["reason"] for s in kept]
              == ["Not full market price"], [s["reason"] for s in kept])
    json.dumps(E)  # must be serialisable
    return E


def export_like(E: dict) -> dict:
    """What a correct model export looks like for expected values E (format fixed here)."""
    r, c = E["rows"], E["rows"]["flags"]
    return {
        "reasons": [{"exclusion_reason": k, "all_years": v, "in_years": r["reason_in_years"][k]}
                    for k, v in r["reason_all_years"].items()],
        "totals": [{"fact_rows": r["fact_sale"], **c, "new": r["status"]["New"],
                    "second_hand": r["status"]["Second-hand"], "included_over_5m": r["included_over_5m"],
                    "unmatched_date": 0, "unmatched_county": 0, "unmatched_status": 0}],
        "by_year": [{"year": int(y), "sales": n} for y, n in r["by_year"].items()],
        "strata": [{"stratum": k.replace("|", " | "), "weight": v}
                   for k, v in E["strata"]["base_weights"].items()],
        "annual": [{"area": a, "year": int(y), **v} for a, ys in E["annual"].items() for y, v in ys.items()],
        "county": [{"county": c_, "year": int(y), **v} for c_, ys in E["county"].items() for y, v in ys.items()],
        "sensitivity": [{"area": a, "year": int(y), "n_none": v["none"]["n"], "median_none": v["none"]["median"],
                         "n_r5b": v["R5b"]["n"], "median_r5b": v["R5b"]["median"], "n_r5": v["R5"]["n"],
                         "median_r5": v["R5"]["median"]} for a, ys in E["sensitivity"].items()
                        for y, v in ys.items()],
    }


def row(export: dict, table: str, **keys) -> dict:
    return next(r for r in export[table] if all(r[k] == v for k, v in keys.items()))


def part2(E: dict) -> None:
    good = export_like(E)
    diffs, n = verify.compare(E, good)
    check("compare: correct export passes", not diffs and n > 100, f"{len(diffs)} diffs, {n} values {diffs[:2]}")
    noise = copy.deepcopy(good)
    row(noise, "annual", area="Dublin", year=2016)["stratified_index"] *= 1 + 1e-12
    check("compare: floating-point noise passes", not verify.compare(E, noise)[0])

    def broken(name, change):
        bad = copy.deepcopy(good)
        change(bad)
        diffs, _ = verify.compare(E, bad)
        check(f"compare detects: {name}", len(diffs) >= 1, diffs[:1])

    broken("median off by 1 euro", lambda b: row(b, "annual", area="Dublin", year=2016).update(median=500_001))
    broken("one sale missing", lambda b: row(b, "reasons", exclusion_reason="Included").update(all_years=24))
    broken("index off by 0.001", lambda b: row(b, "annual", area="Dublin", year=2016).update(
        stratified_index=112.001))
    broken("blank where a value is expected", lambda b: row(b, "annual", area="Dublin", year=2016).update(rppi=None))
    broken("value where blank is expected", lambda b: row(b, "sensitivity", area="Dublin", year=2016).update(
        median_r5=None))
    broken("county row missing", lambda b: b["county"].remove(row(b, "county", county="Cork", year=2016)))
    broken("extra row", lambda b: b["annual"].append(dict(row(b, "annual", area="Dublin", year=2016), year=2030)))
    broken("table missing", lambda b: b.pop("strata"))
    broken("stratum merged differently", lambda b: row(b, "strata", stratum="Cork | All").update(
        stratum="Cork | New"))
    broken("unmatched fact rows", lambda b: b["totals"][0].update(unmatched_county=3))
    broken("duplicated row", lambda b: b["by_year"].append(dict(b["by_year"][0])))
    check("self-test of the comparison passes", verify.self_test(E, good) == [], verify.self_test(E, good))


def main() -> int:
    if verify is None:
        check("verify module exists", False)
    else:
        try:
            E = part1()
        except Exception as e:  # noqa: BLE001
            check("part 1 runs", False, f"{type(e).__name__}: {e}")
        else:
            if "part2" in globals():
                globals()["part2"](E)
    for n, ok, det in results:
        if not ok:
            print(f"[FAIL] {n}  {det[:150]}")
    failed = sum(not ok for _, ok, _ in results)
    print(f"{len(results) - failed}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

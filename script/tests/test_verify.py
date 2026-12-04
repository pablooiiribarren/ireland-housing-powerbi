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
import tempfile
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
        **{k: v for k, v in verify.expected_tables(E).items() if k.startswith("report_") or k == "tables"},
    }


def row(export: dict, table: str, **keys) -> dict:
    return next(r for r in export[table] if all(r[k] == v for k, v in keys.items()))


def part2(E: dict) -> None:
    # a source row and a table count, so that every injected error has something to change
    E["report"].setdefault("sources", [{"sort_order": 1, "source": "s", "attribution": "a", "licence": "l",
                                        "downloaded": "d"}])
    E.setdefault("tables", {"dim_date": 1})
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


# ---------------------------------------------------------------- part 3: report measures
# Worked out by hand on the same fixture, with 2016 as the report year, before the code existed.
EXPECTED_AREAS = {  # median, median change, stratified change, RPPI change, mix effect, remaining gap
    "Dublin": (500_000, 500 / 300 - 1, 0.12, 0.065, 500 / 300 * 100 - 112, 5.5),
    "Rest of Ireland": (185_000, -0.075, 8.9 / 7 - 1, 0.10, 92.5 - 890 / 7, 890 / 7 - 110),
}
EXPECTED_TEXT = {
    "overview": "2015 to 2016, mix-adjusted: which of Dublin and the rest of Ireland rose more depends on the "
                "bulk-sale rule (Dublin +12.0% to +12.0%, rest +11.6% to +27.1%). CSO price index (RPPI): "
                "+6.5% and +10.0%.",
    # by hand: mix-adjusted minus raw, in points, under none / R5b / R5. Dublin -54.7, -54.7, +32.0;
    # rest +36.6, +34.6, +34.6
    "mix": "2015 to 2016, range over three bulk-sale rules. Mix-adjusted change against raw median change, in "
           "points: Dublin 54.7 below to 32.0 above; rest of Ireland 34.6 to 36.6 above.",
    # county index 2016: Dublin 112 under every rule, Cork 150, Galway 82.75 with no rule and 110 otherwise
    "counties": "2016 stratified index (2015 = 100), range over three bulk-sale rules: Dublin 112.0 to 112.0, "
                "rank 2 of 3 counties under each; median of the counties 112.0 to 112.0.",
    "pooled_counties": "* Cork: new and second-hand sales are pooled (too few sales of one type in some year). "
                       "All are among the 2 counties with the fewest included sales in 2016 (4 to 4). "
                       "Do not read their rank as a finding, including Cork's first place under R5b.",
    "data": "25 of 30 register records from 2015–2016 enter the price measures. Mix-adjusted rise by bulk-sale "
            "rule: Dublin +12.0% to +12.0%, rest +11.6% to +27.1%.",
    "pooled": "New and second-hand sales are pooled in Cork (too few sales of one type in some year).",
}
MANIFEST = {"files": [
    {"path": "data/raw/PPR-ALL.zip", "licence": "PSRA re-use terms (https://x): y",
     "downloaded_at_utc": "2026-12-04T09:49:15+00:00", "checks": {"rows": 32}},
    {"path": "data/ref/HPM09.json", "licence": "CC BY 4.0 (https://x). y",
     "downloaded_at_utc": "2026-01-05T09:49:16+00:00", "checks": {}},
    {"path": "data/ref/HPA02.json", "licence": "CC BY 4.0 (https://x). y",
     "downloaded_at_utc": "2026-12-04T09:49:20+00:00", "checks": {}},
    {"path": "data/ref/HPM02.json", "licence": "CC BY 4.0", "downloaded_at_utc": "2026-12-04T00:00:00+00:00"},
]}


def part3(E: dict) -> None:
    R = E.get("report")
    check("report block exists", R is not None)
    if R is None:
        return
    check("report year", R["year"] == 2016, R["year"])
    for area, values in EXPECTED_AREAS.items():
        r = R["areas"][area]
        got = (r["median"], r["median_change"], r["stratified_change"], r["rppi_change"],
               r["mix_effect"], r["remaining_gap"])
        check(f"report {area}", all(close(a, b) for a, b in zip(got, values)), got)
    for name, text in EXPECTED_TEXT.items():
        check(f"report text: {name}", R["texts"][name] == text, R["texts"][name])
    check("register rows and duplicates", (R["register_rows"], R["duplicates_removed"]) == (32, 2),
          (R["register_rows"], R["duplicates_removed"]))
    # change under each bulk-sale rule, by hand: the fixture's pair (R5 only) is Dublin's, its group of
    # three (R5b and R5) is Galway's. (raw median change, stratified change, stratified index - RPPI)
    for area, by_rule in {
        "Dublin": {"none": (500 / 300 - 1, 0.12, 5.5), "R5b": (500 / 300 - 1, 0.12, 5.5), "R5": (-0.2, 0.12, 5.5)},
        "Rest of Ireland": {"none": (-0.25, 7.81 / 7 - 1, 781 / 7 - 110), "R5b": (-0.075, 8.9 / 7 - 1, 890 / 7 - 110),
                            "R5": (-0.075, 8.9 / 7 - 1, 890 / 7 - 110)},
    }.items():
        for rule, values in by_rule.items():
            got = R.get("rules", {}).get(area, {}).get(rule, {})
            check(f"rules {area} {rule}", all(close(got.get(k), v) for k, v in
                  zip(("median_change", "stratified_change", "remaining_gap"), values)), got)
    check("range of differences: all above", verify.range_phrase([13.4, 13.5, 17.6]) == "13.4 to 17.6 above")
    check("range of differences: all below", verify.range_phrase([-17.6, -13.4, -13.5]) == "13.4 to 17.6 below")
    check("range of differences: both sides", verify.range_phrase([3.5, -5.0, -6.0]) == "6.0 below to 3.5 above")
    check("which rose more: all rules agree", verify.rose_phrase([(0.6, 1.2), (0.7, 1.3)])
          == "Dublin rose less than the rest of Ireland under all three bulk-sale rules"
          and verify.rose_phrase([(1.4, 1.2), (1.5, 1.3)])
          == "Dublin rose more than the rest of Ireland under all three bulk-sale rules")
    got = {x["area"]: (x["mix_range"], x["rppi_range"]) for x in verify.report_tables(E).get("report_rules", [])}
    check("range columns of the report tables", got == {
        "Dublin": ("54.7 below to 32.0 above", "5.5 to 5.5 above"),
        "Rest of Ireland": ("34.6 to 36.6 above", "1.6 to 17.1 above")}, got)
    row_ = next((x for x in verify.report_tables(E).get("report_rules", []) if x["area"] == "Dublin"), {})
    check("rules table has one column per measure and rule", sorted(row_) == sorted(
        ["area", "mix_range", "rppi_range"]
        + [f"{m}_{r}" for m in ("raw", "adj", "gap") for r in ("none", "r5b", "r5")]), sorted(row_))
    labels = sorted(x["exclusion_label"] for x in verify.report_tables(E)["report_reasons"])
    check("reason labels carry the euro sign", labels
          == ["Below €25,000", "Included", "Not full market price", "Probable bulk sale (R5b)"], labels)
    inside = verify.compute(register(), rppi_doc(), years=[2015], min_n=0)["report"]["texts"]["data"]
    # by hand, 2015 only: Dublin 5 of 6 records included, the rest 7 of 7
    check("data subtitle counts the report years only",
          inside.startswith("12 of 13 register records from 2015–2015"), inside)
    check("axis bounds", (R["axis_min"], R["axis_max"]) == (50, 200), (R["axis_min"], R["axis_max"]))
    check("county colours", (R["county"]["Dublin"]["colour"], R["county"]["Cork"]["colour"])
          == ("#0072B2", "#D55E00"))
    check("county labels mark the pooled county", (R["county"]["Cork"]["label"], R["county"]["Dublin"]["label"])
          == ("Cork *", "Dublin"), R["county"])
    check("county latest", close(R["county"]["Galway"]["stratified_index"], 110.0), R["county"]["Galway"])
    rows = verify.source_rows(MANIFEST)
    check("sources: three, in order, with short licence and English date",
          [(x["sort_order"], x["licence"], x["downloaded"]) for x in rows]
          == [(1, "PSRA re-use terms", "4 December 2026"), (2, "CC BY 4.0", "5 January 2026"),
              (3, "CC BY 4.0", "4 December 2026")], rows)
    check("rounding is half away from zero", (verify.number(0.25, 1), verify.number(-0.25, 1),
          verify.number(1234567.5, 0)) == ("0.3", "-0.3", "1,234,568"))

    E["report"]["sources"] = rows
    good = export_like(E)
    check("compare: correct report export passes", not verify.compare(E, good)[0], verify.compare(E, good)[0][:2])
    for name, change in {
        "card off": lambda b: b["report_cards"][0].update(dublin_median_price=1),
        "text differs": lambda b: b["report_cards"][0].update(overview="x"),
        "county colour": lambda b: b["report_county"][0].update(colour="#000000"),
        "source date": lambda b: b["report_sources"][0].update(downloaded="x"),
    }.items():
        bad = copy.deepcopy(good)
        change(bad)
        check(f"compare detects (report): {name}", verify.compare(E, bad)[0])


def part4(tmp: Path) -> None:
    lf = bytes([123, 10]) + b' "a": 1' + bytes([10, 125])
    (tmp / "lf.json").write_bytes(lf)
    (tmp / "crlf.json").write_bytes(lf.replace(bytes([10]), bytes([13, 10])))
    check("manifest hash ignores line endings (git may convert them in a clone)",
          verify.input_hash(tmp / "lf.json") == verify.input_hash(tmp / "crlf.json")
          if hasattr(verify, "input_hash") else False)
    visual = {"visual": {"query": {"queryState": {"Y": {"projections": [
        {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "fact_sale"}}, "Property": "Covered"}}},
        {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "fact_sale"}}, "Property": "Nobody"}}}]}}}}}
    folder = tmp / "report" / "definition" / "pages" / "p" / "visuals" / "v"
    folder.mkdir(parents=True)
    (folder / "visual.json").write_text(json.dumps(visual), encoding="utf-8")
    (tmp / "dax").mkdir()
    (tmp / "dax" / "q.dax").write_text('EVALUATE ROW("a", [Covered])', encoding="utf-8")
    missing = verify.uncovered_measures(tmp / "report", tmp / "dax")
    check("a measure used by the report and by no query is reported", missing == ["Nobody"], missing)


def part5(E: dict) -> None:
    """The README figure blocks. E is the fixture after part3 (with its report sources)."""
    if not hasattr(verify, "readme_blocks"):
        check("README check exists", False)
        return
    manifest = {"files": [{"source": "PPR", "url": "https://x/a$b.zip", "licence": "L (u)",
                           "downloaded_at_utc": "2026-12-04T00:00:00+00:00", "sha256": "abc",
                           "path": "data/raw/PPR-ALL.zip"},
                          {"source": "PPR", "url": None, "licence": "L (u)", "path": "data/raw/PPR-ALL.csv",
                           "downloaded_at_utc": "2026-12-04T00:00:00+00:00", "sha256": "def"}]}
    E["tables"] = {"fact_sale": 819668, "fact_rppi": 4560, "fact_cso_transactions": 3744, "dim_date": 8035,
                   "dim_geography": 26, "dim_property": 2, "dim_rppi_series": 20, "dim_source": 3}
    E["chance"] = {"observed": {"not_round_pairs": 100, "round_pairs": 2000, "pairs": 4000, "groups_of_3": 100, "rows_3plus": 1000},
                   "all": {"not_round_pairs": 104, "round_pairs": 1960, "pairs": 3960, "groups_of_3": 94, "rows_3plus": 470},
                   "without_3plus": {"not_round_pairs": 21, "round_pairs": 1680, "pairs": 3160, "groups_of_3": 50, "rows_3plus": 170}}

    def readme(lang):
        blocks = verify.readme_blocks(E, manifest, lang)
        body = "".join(f"<!-- figures:{n} -->\n{b}<!-- /figures:{n} -->\n" for n, b in blocks.items())
        return f"# T\n\n## A 2015\n\n![p](docs/p.png)\n\n1. step `x 77`\n\n{body}"

    en, es = readme("en"), readme("es")
    check("README: data model rows in each language",
          "| `dim_date` | 8,035 |" in en and "| `dim_date` | 8.035 |" in es, en[-1500:])
    check("README: the CSV inside the register zip is listed with its sha256",
          "| PPR-ALL.csv | inside PPR-ALL.zip |" in en and "| PPR-ALL.csv | dentro de PPR-ALL.zip |" in es
          and "`def`" in en, en[-1500:])
    check("README: measures are counted from the model definition",
          getattr(verify, "count_measures", lambda: None)() == 75)
    check("README: Dublin median in each language", "| €500,000 |" in en and "| 500.000 € |" in es, es[:300])
    check("README: chance shares as ranges, in each language",
          "| Groups of exactly 2, both prices round | 2,000 | 84% to 98% |" in en
          and "| Filas en grupos de 3 o más | 1.000 | entre el 17 % y el 47 % |" in es, es[:1500])
    check("README: signed percentage in Spanish", "+12,0 %" in es, es[:600])

    check("README: gaps are ranges in words, in each language",
          "54.7 below to 32.0 above" in en and "from 54,7 below" not in es
          and "de 54,7 por debajo a 32,0 por encima" in es and "de 34,6 a 36,6 por encima" in es, es[:900])
    check("README: no single signed gap anywhere in the blocks", all(
        x not in en for x in ("+5.5", "-54.7", "+34.6", "minus RPPI", "minus mix-adjusted")), en[:900])
    check("README: rises show the main rule and the range", "+12.0% (+12.0% to +12.0%)" in en, en[:900])

    def problems(a, b):
        return verify.check_readmes({"en": a, "es": b}, E, manifest)

    check("README: correct pair passes", problems(en, es) == [], problems(en, es))
    check("README: a changed figure is found", problems(en.replace("€500,000", "€500,001"), es) != [])
    check("README: a number written by hand is found",
          problems(en + "\nAbout 42 sales.\n", es + "\nUnas 42 ventas.\n") != [])
    check("README: a definition may be written",
          problems(en + "\nBelow €25,000.\n", es + "\nMenos de 25.000 €.\n") == [])
    check("README: a missing block is found", problems(verify.BLOCK.sub("", en, count=1), es) != [])
    check("README: the translation lacking an image is found", problems(en, es.replace("![p](docs/p.png)", "")) != [])
    tree = "\n```text\ndocs/  {}\n```\n"
    check("README: a text block may be translated", problems(en + tree.format("notes"), es + tree.format("notas")) == [],
          problems(en + tree.format("notes"), es + tree.format("notas")))
    check("README: a text block missing in one language is found", problems(en + tree.format("notes"), es) != [])
    check("README: a command that differs is found",
          problems(en + "\n```\ngit a\n```\n", es + "\n```\ngit b\n```\n") != [])
    check("README: a number in one language only is found", problems(en + "\nSince 2010.\n", es) != [])


def part6(tmp: Path) -> None:
    """Fixed texts of the report: the footer on every page and every number written by hand."""
    if not hasattr(verify, "check_report"):
        check("report text check exists", False)
        return
    entry = {"downloaded_at_utc": "2026-03-07T10:00:00+00:00"}
    manifest = {"files": [{"path": path, **entry} for path in
                          ("data/raw/PPR-ALL.zip", "data/ref/HPM09.json", "data/ref/HPA02.json")]}
    footer = verify.footer_paragraphs(manifest)
    joined = " ".join(footer)
    check("footer: download date from the manifest", joined.count("7 March 2026") == 2, joined)
    check("footer: publishers, licence, changes and no endorsement", all(x in joined for x in (
        "Property Services Regulatory Authority", "Central Statistics Office", "CC BY 4.0", "\u20ac25,000",
        "not endorsed by the PSRA or the CSO")), joined)

    def literal(text):
        return {"expr": {"Literal": {"Value": "'" + text.replace("'", "''") + "'"}}}

    def textbox(paragraphs):
        return {"visual": {"visualType": "textbox", "objects": {"general": [{"properties": {
            "paragraphs": [{"textRuns": [{"value": t}]} for t in paragraphs]}}]}}}

    def titled(title):
        return {"visual": {"visualType": "tableEx", "visualContainerObjects": {
            "title": [{"properties": {"text": literal(title), "fontColor": literal("#252423")}}],
            "general": [{"properties": {"altText": literal("Table, 2015 equals 100.")}}]}}}

    def report(name, pages):
        root = tmp / name
        for page, visuals in pages.items():
            folder = root / "definition" / "pages" / page
            folder.mkdir(parents=True)
            (folder / "page.json").write_text(json.dumps({"displayName": page}), encoding="utf-8")
            for i, visual in enumerate(visuals):
                (folder / "visuals" / str(i)).mkdir(parents=True)
                (folder / "visuals" / str(i) / "visual.json").write_text(json.dumps(visual), encoding="utf-8")
        return verify.check_report(root, manifest, pooled=4)

    good = [textbox(footer), titled("Change 2015 to 2025, R5b: the four starred counties")]
    check("report texts: a correct report passes", report("ok", {"a": good, "b": good}) == [],
          report("ok2", {"a": good}))
    check("report texts: a page without the footer is found", report("nofoot", {"a": good, "b": good[1:]}) != [])
    altered = [footer[0].replace("7 March", "8 March"), *footer[1:]]
    check("report texts: an altered footer date is found", report("date", {"a": [textbox(altered), good[1]]}) != [])
    check("report texts: a number written by hand in a title is found",
          report("title", {"a": good + [titled("Dublin rose 65.6%")]}) != [])
    check("report texts: a number written by hand in a textbox is found",
          report("box", {"a": good + [textbox(["About 42 sales."])]}) != [])
    check("report texts: a wrong count of pooled counties is found",
          report("words", {"a": good + [textbox(["In the five starred counties the mix is not held."])]}) != [])


def part7() -> None:
    """Row counts of the model tables, worked out by hand."""
    if not hasattr(verify, "table_rows"):
        check("table row counts exist", False)
        return

    def cube(dims, values=None):
        doc = {"id": [], "size": [], "dimension": {}, "value": values}
        for i, (label, cats) in enumerate(dims):
            key = f"d{i}"
            doc["id"].append(key)
            doc["size"].append(len(cats))
            doc["dimension"][key] = {"label": label, "category": {
                "index": [str(n) for n in range(len(cats))], "label": {str(n): c for n, c in enumerate(cats)}}}
        return doc

    # 2 statistics x 2 months x 3 series; the index has one blank value: 6 - 1 = 5 rows
    hpm = cube([("Statistic", ["Residential Property Price Index", "Percentage Change"]),
                ("Month", ["2015 January", "2015 February"]),
                ("Type of Residential Property", ["a", "b", "c"])], [1, 2, None, 4, 5, 6, 7, 7, 7, 7, 7, 7])
    # 3 years x (3 counties - "All Counties") x 2 statuses x 2 sale types = 24 rows
    hpa = cube([("Year", ["2015", "2016", "2017"]), ("County", ["All Counties", "Carlow", "Dublin"]),
                ("Dwelling Status", ["All", "New"]), ("Type of Sale", ["All", "Market"])])
    got = verify.table_rows(fact_sale=10, hpm09=hpm, hpa02=hpa)
    want = {"fact_sale": 10, "fact_rppi": 5, "fact_cso_transactions": 24, "dim_date": 8035,
            "dim_geography": 26, "dim_property": 2, "dim_rppi_series": 3, "dim_source": 3}
    check("table row counts", got == want, got)
    E = {"tables": want, "rows": None}
    check("compare: a table row count that differs is reported",
          verify.compare_table(E["tables"], [{**want, "dim_date": 8034}]) != []
          and verify.compare_table(E["tables"], [want]) == [])


def part8() -> None:
    """Chance estimate of bulk-looking groups, worked out by hand."""
    if not hasattr(verify, "chance_groups"):
        check("chance estimate exists", False)
        return

    def sale(month, day, price, addr, status="Second-hand"):
        return {"date": dt.date(2020, month, day), "county": "Cork", "price": float(price), "addr": addr,
                "status": status}

    # every price in a month is the same, so shuffling changes nothing
    fixed = [sale(1, 1, 100000, "a"), sale(1, 1, 100000, "b"),                           # a pair at a round price
             sale(2, 1, 200000, "c"), sale(2, 1, 200000, "d"), sale(2, 1, 200000, "e"),  # a group of three
             sale(3, 1, 100500, "f"), sale(3, 1, 100500, "g"),                           # a pair, not round
             sale(4, 1, 300000, "h"), sale(4, 1, 300000, "h")]                           # one address: not a group
    got = verify.chance_groups(fixed, reps=2)
    observed = {"pairs": 2, "round_pairs": 1, "not_round_pairs": 1, "groups_of_3": 1, "rows_3plus": 3}
    check("chance: observed groups", got["observed"] == observed, got["observed"])
    check("chance: unchanged when every price in a month is equal", got["all"] == observed, got["all"])
    check("chance: groups of 3+ left out of the second variant",
          got["without_3plus"] == {**observed, "groups_of_3": 0, "rows_3plus": 0}, got["without_3plus"])

    # two sales at X on one day and two at Y on another: of the 6 ways to deal the 4 prices, 2 keep both
    # days equal (2 pairs) and 4 give none, so 2/3 of a pair is expected
    mixed = [sale(5, 1, 100000, "a"), sale(5, 1, 100000, "b"), sale(5, 2, 200000, "c"), sale(5, 2, 200000, "d")]
    got = verify.chance_groups(mixed, reps=4000)
    check("chance: expected number of pairs under shuffling", abs(got["all"]["pairs"] - 2 / 3) < 0.05, got["all"])
    check("chance: the same result on every run", verify.chance_groups(mixed, reps=5) == verify.chance_groups(mixed, reps=5))
    if not hasattr(verify, "chance_agreement"):
        check("chance: agreement check exists", False)
        return
    base = {"observed": {"pairs": 100, "round_pairs": 80, "not_round_pairs": 5, "groups_of_3": 10, "rows_3plus": 40},
            "all": {"pairs": 98, "round_pairs": 78, "not_round_pairs": 5, "groups_of_3": 9, "rows_3plus": 18},
            "without_3plus": {"pairs": 80, "round_pairs": 67, "not_round_pairs": 1, "groups_of_3": 5, "rows_3plus": 7}}
    check("chance: two equal routes agree", verify.chance_agreement(base, base) == [])
    near = {**base, "all": {**base["all"], "pairs": 98.9}}
    check("chance: under 1 point apart is agreement", verify.chance_agreement(base, near) == [])
    far = {**base, "all": {**base["all"], "pairs": 99.5}}
    check("chance: injected difference in a share is caught", len(verify.chance_agreement(base, far)) == 1)
    other = {**base, "observed": {**base["observed"], "pairs": 101}}
    check("chance: injected difference in an observed count is caught",
          any("observed" in p for p in verify.chance_agreement(base, other)))
    check("chance: a missing second route is caught", verify.chance_agreement(base, None) != [])


def part9(tmp: Path) -> None:
    """Fixes from the second review: sensitivities worked out by hand, agreement, model hash."""
    needed = ("robustness", "robustness_agreement", "rules_agreement", "model_hash")
    missing = [n for n in needed if not hasattr(verify, n)]
    if missing:
        check("review fixes exist", False, str(missing))
        return

    def sale(area, county, status, year, price, bulk=False):
        return {"area": area, "county": county, "status": status, "year": year, "price": float(price),
                "nfmp": False, "below": False, "bulk_r5": bulk, "bulk_r5b": bulk, "included": not bulk}

    cork = [sale("Rest of Ireland", "Cork", s, y, p) for s, y, p in
            (("Second-hand", 2015, 100), ("Second-hand", 2015, 100), ("New", 2015, 200),
             ("Second-hand", 2025, 150), ("Second-hand", 2025, 150), ("New", 2025, 400), ("New", 2025, 400))]
    cork.append(sale("Rest of Ireland", "Cork", "New", 2025, 999, bulk=True))
    dublin = [sale("Dublin", "Dublin", s, y, p) for s, y, p in
              (("Second-hand", 2015, 100), ("New", 2015, 100), ("Second-hand", 2025, 200), ("New", 2025, 100))]
    got = verify.robustness(cork + dublin, set(), [2015, 2025])
    rest, dub = got["Rest of Ireland"], got["Dublin"]
    close = lambda a, b: abs(a - b) < 1e-9
    check("VAT: raw median rise with 13.5% on new homes", close(rest["vat"]["R5b"]["median_change"], 2.02)
          and close(dub["vat"]["R5b"]["median_change"], 156.75 / 106.75 - 1), got)
    check("VAT: a stratum ratio does not change", close(rest["vat"]["R5b"]["stratified_change"], 2 / 3), rest)
    check("VAT: with no rule the bulk sale counts", rest["vat"]["none"]["median_change"] > 2.02, rest)
    check("value weights", close(rest["value_weighted_change"], 0.75) and close(dub["value_weighted_change"], 0.5), got)
    check("bulk share by dwelling status", rest["bulk_share"] == {"New": 25.0, "Second-hand": 0.0}, rest)

    check("two equal routes of the sensitivities agree", verify.robustness_agreement(got, got) == [])
    other = json.loads(json.dumps(got))
    other["Dublin"]["vat"]["R5"]["median_change"] += 0.001
    check("an injected difference in a sensitivity is caught", len(verify.robustness_agreement(got, other)) == 1)
    check("a missing second route is caught", verify.robustness_agreement(got, None) != [])

    rows = {"removed_R3": 3, "removed_R3b": 1,
            "reason_all_years": {"Not full market price": 5, "Bulk sale (R5b)": 4, "Below EUR 25,000": 2}}
    seq = {"R1 x": 0, "R3 exact": 3, "R3b near": 1, "R4 NFMP": 5, "R5b bulk": 4, "R6c price": 2}
    check("rule counts of the two scripts agree", verify.rules_agreement(rows, seq) == [])
    check("a different rule count is caught", len(verify.rules_agreement(rows, {**seq, "R4 NFMP": 6})) == 1)

    model = tmp / "model" / "tables"
    model.mkdir(parents=True)
    (model / "t.tmdl").write_bytes(b"measure a = 1\n")
    first = verify.model_hash(model.parent)
    (model / "t.tmdl").write_bytes(b"measure a = 1\r\n")
    check("model hash ignores line endings", verify.model_hash(model.parent) == first)
    (model / "t.tmdl").write_bytes(b"measure a = 2\n")
    check("model hash changes with a measure", verify.model_hash(model.parent) != first)

    names = " ".join(verify.injected_errors())
    check("errors are injected into every report table too",
          all(w in names for w in ("area figure", "rules table", "reason count", "source row", "row count of a table")),
          names)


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
            try:
                part3(E)
                with tempfile.TemporaryDirectory() as t:
                    part4(Path(t))
                part5(E)
                part7()
                part8()
                with tempfile.TemporaryDirectory() as t:
                    part9(Path(t))
                with tempfile.TemporaryDirectory() as t:
                    part6(Path(t))
            except Exception as e:  # noqa: BLE001
                check("report parts run", False, f"{type(e).__name__}: {e}")
    for n, ok, det in results:
        if not ok:
            print(f"[FAIL] {n}  {det[:150]}")
    failed = sum(not ok for _, ok, _ in results)
    print(f"{len(results) - failed}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

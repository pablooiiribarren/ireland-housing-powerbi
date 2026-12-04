#!/usr/bin/env python3
"""Compare PPR counts and medians with CSO official figures -> docs/contrast.md.

Comparisons
  A. Annual transaction volumes, national and by county
     PPR rows  vs  CSO HPM02 Volume of Sales (Stamp Duty Event = Executions,
     because PPR "Date of Sale" is the deed date entered on the stamp duty return).
  B. Annual median price, national and Dublin
     PPR (excl. Not Full Market Price)  vs  CSO HPA02 market median
     (all buyers, and household buyers).
  C. Naive PPR median index vs RPPI (HPM09), 2015 = 100, annual
     Indicative only: shows how far a raw median drifts from a mix-adjusted index.

  D. Annual medians by dwelling status (new / existing).
  E. Gap in market volumes vs non-household purchases and very large PPR prices.

Only calendar years present in both sources are compared, and only once they are
complete: the run date must be after 1 April of the following year.
Usage: python script/contrast_official.py
"""
from __future__ import annotations

import datetime as dt
import statistics
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify  # noqa: E402 - block F applies the checked cleaning rules
from common import (DOCS_DIR, PPR_CSV_DEFAULT, REF_DIR, dwelling_status,  # noqa: E402
                    jsonstat_to_df, load_jsonstat, load_ppr, md_table, month_code_to_period)


def find_col(df: pd.DataFrame, *keywords: str) -> str:
    for c in df.columns:
        if not c.endswith("_code") and all(k.lower() in c.lower() for k in keywords):
            return c
    raise KeyError(f"no column matching {keywords} in {list(df.columns)}")


def pick(df: pd.DataFrame, col: str, label: str) -> pd.DataFrame:
    m = df[col].str.lower() == label.lower()
    if not m.any():
        raise KeyError(f"'{label}' not in {col}: {sorted(df[col].unique())[:30]}")
    return df[m]


def cso_monthly(table: str) -> pd.DataFrame:
    df = jsonstat_to_df(load_jsonstat(REF_DIR / f"{table}.json"))
    mcol = find_col(df, "month")
    df["period"] = df[f"{mcol}_code"].map(month_code_to_period)
    if df["period"].isna().any():
        bad = df.loc[df["period"].isna(), f"{mcol}_code"].unique()[:5]
        raise ValueError(f"{table}: unparsed month codes {bad}")
    df["year"] = df["period"].map(lambda p: p.year)
    return df


def complete_years(periods: pd.Series) -> set[int]:
    s = pd.Series(list(periods)).drop_duplicates()
    counts = s.map(lambda p: p.year).value_counts()
    return set(counts[counts == 12].index)


def year_is_complete(year: int, today: dt.date) -> bool:
    """44 days to file a stamp duty return, plus late returns."""
    return today > dt.date(year + 1, 4, 1)


def main(today: dt.date | None = None) -> int:
    for p in [PPR_CSV_DEFAULT, REF_DIR / "HPM02.json", REF_DIR / "HPA02.json", REF_DIR / "HPM09.json"]:
        if not p.exists():
            print(f"[FAIL] missing {p}. Run script/download_data.py first.")
            return 1

    ppr, _ = load_ppr(PPR_CSV_DEFAULT)
    raw_cols = [c for c in ppr.columns if c in ("date_raw", "address", "postal_code", "eircode",
                "county", "price_raw", "nfmp_raw", "vat_excl_raw", "description", "size_desc")]
    ppr = ppr.dropna(subset=["sale_date", "price"])
    ppr = ppr[~ppr.duplicated(subset=raw_cols, keep="first")]
    ppr["year"] = ppr["sale_date"].dt.year
    ppr["period"] = ppr["sale_date"].dt.to_period("M")
    ppr["county_n"] = ppr["county"].str.strip().str.title()
    today = today or dt.date.today()
    ppr_complete = {y for y in ppr["year"].unique() if year_is_complete(int(y), today)}

    out = ["# Contrast with official figures (CSO)\n",
           f"Generated {dt.datetime.now().isoformat(timespec='seconds')} by `script/contrast_official.py`. "
           "PPR rows exclude unparseable dates/prices and exact duplicates; nothing else is removed "
           "unless stated.\n",
           "A year is compared only if the run date is after 1 April of the following year: a stamp duty "
           "return is due 44 days after the deed and some arrive later. Later years are left out.\n"]

    # ---- A. Volumes ---------------------------------------------------------
    h2 = cso_monthly("HPM02")
    stat, county, status, event, buyer, sale = (find_col(h2, "statistic"), find_col(h2, "county"),
        find_col(h2, "dwelling status"), find_col(h2, "stamp duty"), find_col(h2, "buyer"), find_col(h2, "type of sale"))
    years = sorted((complete_years(h2["period"]) & ppr_complete))
    base = pick(pick(h2, status, "All Dwelling Statuses"), buyer, "All Buyer Types")
    vol = pick(base, stat, "Volume of Sales")

    def cso_vol(ev: str, st: str) -> pd.DataFrame:
        d = pick(pick(vol, event, ev), sale, st)
        return d.groupby(["year", county])["value"].sum(min_count=1).unstack()

    exec_all = cso_vol("Executions", "All Sale Types")
    exec_mkt = cso_vol("Executions", "Market")
    fil_all = cso_vol("Filings", "All Sale Types")
    nat = pd.DataFrame({
        "PPR all rows": ppr.groupby("year").size(),
        "PPR excl. NFMP": ppr[ppr["nfmp"] != True].groupby("year").size(),  # noqa: E712
        "CSO executions, all sale types": exec_all["All Counties"],
        "CSO executions, market": exec_mkt["All Counties"],
        "CSO filings, all sale types": fil_all["All Counties"],
    }).loc[years]
    low = ppr[(ppr["nfmp"] != True) & (ppr["price"] < 25_000)].groupby("year").size()  # noqa: E712
    nat.insert(2, "PPR excl. NFMP, price < €25,000", low.reindex(nat.index, fill_value=0).astype(int))
    nat["PPR all / CSO exec all (%)"] = nat["PPR all rows"] / nat["CSO executions, all sale types"] * 100
    nat["PPR excl. NFMP / CSO exec market (%)"] = nat["PPR excl. NFMP"] / nat["CSO executions, market"] * 100

    last_y = years[-1]
    ppr_c = ppr[ppr["year"] == last_y].groupby("county_n").size()
    cty = pd.DataFrame({"PPR all rows": ppr_c,
                        "CSO executions, all sale types": exec_all.loc[last_y].drop("All Counties")})
    cty["ratio %"] = cty["PPR all rows"] / cty["CSO executions, all sale types"] * 100
    unmatched = sorted(set(ppr_c.index) ^ set(exec_all.columns.drop("All Counties")))
    out += ["## A. Annual volumes\n",
            "CSO table HPM02, Dwelling Status = All, Type of Buyer = All Buyer Types. "
            "Executions are dated by deed date (comparable to PPR Date of Sale); filings by filing date. "
            "The CSO treats a sale below €25,000 as non-market (RPPI Technical Paper, Table 2); the third "
            "column counts such rows among those the PPR does not flag.\n",
            md_table(nat, floatfmt="{:,.1f}"),
            f"\n### By county, {last_y}\n", md_table(cty.sort_values("ratio %"), floatfmt="{:,.1f}"),
            f"\nCounty labels not matched between sources: {unmatched or 'none'}\n"]

    # ---- B. Medians (annual table HPA02: true annual medians) --------------
    a2 = jsonstat_to_df(load_jsonstat(REF_DIR / "HPA02.json"))
    ycol = find_col(a2, "year")
    a2["year"] = a2[f"{ycol}_code"].astype(int)
    sa, ca, da, ea, ba, ta = (find_col(a2, "statistic"), find_col(a2, "county"), find_col(a2, "dwelling status"),
                              find_col(a2, "stamp duty"), find_col(a2, "buyer"), find_col(a2, "type of sale"))
    am = pick(pick(pick(pick(a2, sa, "Median Price"), da, "All Dwelling Statuses"), ea, "Executions"), ta, "Market")

    def a2_med(buyer_label: str, county_label: str) -> pd.Series:
        return pick(pick(am, ba, buyer_label), ca, county_label).set_index("year")["value"]

    clean = ppr[ppr["nfmp"] != True]  # noqa: E712
    yrs_b = [y for y in years if y in set(a2["year"])]
    medtab = pd.DataFrame({
        "PPR excl. NFMP, national": clean.groupby("year")["price"].median(),
        "CSO market, all buyers, national": a2_med("All Buyer Types", "All Counties"),
        "CSO market, households, national": a2_med("Household Buyer - All", "All Counties"),
        "PPR excl. NFMP, Dublin": clean[clean["county_n"] == "Dublin"].groupby("year")["price"].median(),
        "CSO market, all buyers, Dublin": a2_med("All Buyer Types", "Dublin"),
        "CSO market, households, Dublin": a2_med("Household Buyer - All", "Dublin"),
    }).loc[yrs_b]
    medtab["national diff vs CSO all buyers (%)"] = (medtab.iloc[:, 0] / medtab.iloc[:, 1] - 1) * 100
    medtab["Dublin diff vs CSO all buyers (%)"] = (medtab.iloc[:, 3] / medtab.iloc[:, 4] - 1) * 100
    out += ["## B. Annual median price (€)\n",
            "CSO table HPA02 (annual), Dwelling Status = All, Stamp Duty Event = Executions, "
            "Type of Sale = Market.\n", md_table(medtab, floatfmt="{:,.0f}")]

    # ---- C. Naive median index vs RPPI ------------------------------------
    h9 = cso_monthly("HPM09")
    s9, t9 = find_col(h9, "statistic"), find_col(h9, "type of residential")
    rppi = h9[h9[s9].str.startswith("Residential Property Price Index")]
    rows = []
    for ppr_mask, rppi_label, name in [
        (pd.Series(True, index=clean.index), "National - all residential properties", "National"),
        (clean["county_n"] == "Dublin", "Dublin - all residential properties", "Dublin"),
    ]:
        r = pick(rppi, t9, rppi_label).groupby("year")["value"].mean()
        m = clean[ppr_mask].groupby("year")["price"].median()
        idx = pd.DataFrame({f"{name}: PPR median index": m / m.loc[2015] * 100,
                            f"{name}: RPPI annual mean (2015=100)": r / r.loc[2015] * 100}).loc[years]
        idx[f"{name}: gap (pts)"] = idx.iloc[:, 0] - idx.iloc[:, 1]
        rows.append(idx)
    out += ["\n## C. Naive PPR median index vs RPPI (2015 = 100), indicative\n",
            "The RPPI is mix-adjusted (hedonic) and restricted to household market purchases; the PPR "
            "median is not. The gap is a rough signal of composition effects plus scope differences, "
            "**not** a measurement of the composition effect on its own.\n",
            md_table(pd.concat(rows, axis=1), floatfmt="{:,.1f}")]

    # ---- D. Medians by dwelling status ---------------------------------------
    st_all = pick(pick(pick(pick(a2, sa, "Median Price"), ea, "Executions"), ta, "Market"), ba, "All Buyer Types")
    ppr_status = dwelling_status(clean["description"])

    def num(x: float, fmt: str = "{:,.0f}") -> str:
        return "" if pd.isna(x) else fmt.format(x)

    out += ["\n## D. Annual median price by dwelling status (€)\n",
            "PPR excl. NFMP vs CSO table HPA02 (Executions, Market, All Buyer Types). The CSO prices include "
            "VAT at 13.5% where applicable (RPPI Technical Paper); the PSRA says new-dwelling prices should be "
            "recorded without VAT. The × 1.135 column multiplies the median of all new dwellings (including the "
            "few flagged VAT Exclusive = No) and stops at 2024: from 8 October 2025 new apartments pay 9% VAT "
            "and the PPR does not distinguish houses from apartments.\n"]
    for title, county_label in [("National", "All Counties"), ("Dublin", "Dublin")]:
        in_area = pd.Series(True, index=clean.index) if title == "National" else clean["county_n"] == "Dublin"

        def ppr_med(st: str) -> pd.Series:
            return clean[in_area & (ppr_status == st)].groupby("year")["price"].median().reindex(yrs_b)

        def cso_med(st: str) -> pd.Series:
            return pick(pick(st_all, da, st), ca, county_label).set_index("year")["value"].reindex(yrs_b)

        p_old, p_new, c_old, c_new = ppr_med("second-hand"), ppr_med("new"), cso_med("Existing"), cso_med("New")
        rows = []
        for y in yrs_b:
            vat = p_new[y] * 1.135 if y <= 2024 else float("nan")
            rows.append({"year": str(y),
                         "PPR second-hand": num(p_old[y]), "CSO existing": num(c_old[y]),
                         "diff %": num((p_old[y] / c_old[y] - 1) * 100, "{:.1f}"),
                         "PPR new": num(p_new[y]), "CSO new": num(c_new[y]),
                         "new diff %": num((p_new[y] / c_new[y] - 1) * 100, "{:.1f}"),
                         "PPR new × 1.135": num(vat),
                         "× 1.135 diff %": num((vat / c_new[y] - 1) * 100, "{:.1f}")})
        out += [f"\n### {title}\n", md_table(pd.DataFrame(rows), index=False)]

    # ---- E. 2019 hypothesis: non-household purchases and very large prices -----
    nonhh = pick(pick(pick(h2, stat, "Volume of Sales"), status, "All Dwelling Statuses"), buyer, "Non-Household Buyer")
    nonhh = pick(pick(pick(nonhh, event, "Executions"), sale, "Market"), county, "All Counties")
    e = pd.DataFrame({"ppr": clean.groupby("year").size(), "cso": exec_mkt["All Counties"],
                      "nonhh": nonhh.groupby("year")["value"].sum(min_count=1)}).loc[years]
    e["gap"] = e["cso"] - e["ppr"]
    e["big"] = clean[clean["price"] > 5_000_000].groupby("year").size().reindex(e.index, fill_value=0)
    d_gap, d_nonhh = e["gap"].diff(), e["nonhh"].diff()
    rows = [{"year": str(y), "PPR excl. NFMP": num(r["ppr"]), "CSO executions, market": num(r["cso"]),
             "gap (CSO - PPR)": num(r["gap"]), "change in gap": num(d_gap[y], "{:+,.0f}"),
             "CSO market, non-household": num(r["nonhh"]), "change in non-household": num(d_nonhh[y], "{:+,.0f}"),
             "PPR excl. NFMP, price > €5,000,000": num(r["big"])} for y, r in e.iterrows()]
    out += ["\n## E. Market volume gap and non-household purchases\n",
            "Hypothesis for the 2019 change of sign in block A: purchases of many dwellings by non-household "
            "buyers. The CSO counts every dwelling; the PPR may hold one row for the whole purchase. If so, the "
            "gap should move with the CSO non-household volume. CSO table HPM02: Volume of Sales, Executions, "
            "Market, All Dwelling Statuses, All Counties; Type of Buyer = All Buyer Types for the gap and "
            "Non-Household Buyer for the comparison. Assessment in docs/estado_proyecto.md, section 8.\n",
            md_table(pd.DataFrame(rows), index=False)]

    # ---- F. Medians with the project's rules applied, under the three bulk-sale rules --------
    # as in the blocks above, rows with an unreadable date or price are left out (the real file has none)
    readable = []
    for row in verify.read_register(PPR_CSV_DEFAULT):
        try:
            dt.datetime.strptime(row[0].strip(), '%d/%m/%Y')
            float(row[4].replace('€', '').replace(',', '').strip())
        except ValueError:
            continue
        readable.append(row)
    sales, _ = verify.build_sales(readable)
    priced = [s for s in sales if not s["nfmp"] and not s["below"] and s["year"] in set(yrs_b)]
    kept = {"no bulk rule": lambda s: True, "R5b": lambda s: not s["bulk_r5b"], "R5 ": lambda s: not s["bulk_r5"]}
    out += ["\n## F. Medians with the project's rules, by bulk-sale rule (€)\n",
            "Blocks A to E apply no cleaning beyond exact duplicates and the NFMP flag. Here the PPR rows are those "
            "of the price measures (R3, R3b, R4, R6c) with no bulk rule, with R5b (the one used) or with R5, against "
            "CSO table HPA02 (Executions, Market) for all buyers and for households. CSO prices include VAT on new "
            "dwellings and the PPR ones do not.\n"]
    for title, county_label, dwelling, status in [
            ("National, all dwellings", "All Counties", "All Dwelling Statuses", None),
            ("Dublin, all dwellings", "Dublin", "All Dwelling Statuses", None),
            ("Dublin, second-hand", "Dublin", "Existing", "Second-hand")]:
        def cso(buyer_label: str) -> pd.Series:
            t = pick(pick(pick(pick(a2, sa, "Median Price"), da, dwelling), ea, "Executions"), ta, "Market")
            return pick(pick(t, ba, buyer_label), ca, county_label).set_index("year")["value"].reindex(yrs_b)

        everyone, households = cso("All Buyer Types"), cso("Household Buyer - All")
        rows = []
        for y in yrs_b:
            row = {"year": str(y)}
            for name, keep in kept.items():
                prices = [s["price"] for s in priced if s["year"] == y and keep(s)
                          and (county_label == "All Counties" or s["county"] == county_label)
                          and (status is None or s["status"] == status)]
                row[name] = num(statistics.median(prices) if prices else float("nan"))
            row["CSO all buyers"], row["CSO households"] = num(everyone[y]), num(households[y])
            rows.append(row)
        out += [f"\n### {title}\n", md_table(pd.DataFrame(rows), index=False)]

    (DOCS_DIR / "contrast.md").write_text("\n".join(out), encoding="utf-8")
    print(f"[OK] {DOCS_DIR / 'contrast.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

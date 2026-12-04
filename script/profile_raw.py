#!/usr/bin/env python3
"""Profile the raw PPR CSV and write docs/profiling.md (+ docs/profiling_summary.json).

Read-only on data/raw/. Individual addresses are NOT written to the docs
(the register is public, but a public repo has no need to republish them);
rows are referenced by `row_id`, the 1-based data-row number in the CSV.

Usage
  python script/profile_raw.py [--csv data/raw/PPR-ALL.csv] [--out docs/profiling.md]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (DOCS_DIR, PPR_CSV_DEFAULT, ROOT, dwelling_status, load_ppr,  # noqa: E402
                    md_table, normalise_address)

CATEGORICAL = ["county", "nfmp_raw", "vat_excl_raw", "description", "size_desc"]
# Words that suggest Irish-language text; detection also flags any non-ASCII.
IRISH_HINTS = re.compile(r"\b(teach|árasán|arasan|cónaithe|nua|atháimhe|méadar|"
                         r"níos|cearnach|idir|nó)\b", re.IGNORECASE)
# 25,000: minimum price of a market sale in the CSO RPPI Technical Paper (Table 2)
LOW_THRESHOLDS = [1_000, 10_000, 25_000, 30_000, 50_000]
HIGH_THRESHOLDS = [2_000_000, 5_000_000, 10_000_000]


def pct(a, b):
    return float("nan") if b == 0 else 100.0 * a / b


def section(title: str, body: str) -> str:
    return f"\n## {title}\n\n{body}\n"


def vat_aware_round(price: pd.Series, status: pd.Series) -> pd.Series:
    """Second-hand: multiple of 1,000. New (recorded without VAT): price x 1.135
    within 1 euro of a multiple of 1,000. Unmapped status counts as not round."""
    off = (price * 1.135) % 1000
    new_round = np.minimum(off, 1000 - off) <= 1 + 1e-6
    return ((status == "second-hand") & (price % 1000 == 0)) | ((status == "new") & new_round)


def chance_estimate(d: pd.DataFrame, reps: int = 20, seed: int = 100) -> dict:
    """Same-date, same-price, same-county groups in the data and as expected by chance. Prices are shuffled
    within county x month x dwelling status, keeping their round / not round class. "all" shuffles every
    row; "without_3plus" first takes out the rows of observed groups of 3 or more. Second route of the
    estimate in verify.py (other code, other random numbers)."""
    d = d.dropna(subset=["sale_date", "price"])
    keys = ["sale_date", "price", "county"]
    status = dwelling_status(d["description"])
    d = d[["sale_date", "price", "county", "addr_norm"]].assign(
        status=status, round=vat_aware_round(d["price"], status).fillna(False).astype(int))

    def tally(t: pd.DataFrame) -> dict:
        g = t.groupby(keys).agg(n=("round", "size"), rounds=("round", "sum"), addrs=("addr_norm", "nunique"))
        g = g[(g["n"] >= 2) & (g["addrs"] >= 2)]
        two = g["n"] == 2
        return {"round_pairs": int((two & (g["rounds"] == 2)).sum()),
                "not_round_pairs": int((two & (g["rounds"] == 0)).sum()), "pairs": int(two.sum()),
                "groups_of_3": int((g["n"] == 3).sum()), "rows_3plus": int(g.loc[g["n"] >= 3, "n"].sum())}

    size = d.groupby(keys)["round"].transform("size")
    result = {"observed": tally(d)}
    rng = np.random.default_rng(seed)
    for name, pool in (("all", d), ("without_3plus", d[size < 3])):
        cell = pool.groupby([pool["county"], pool["sale_date"].dt.year, pool["sale_date"].dt.month,
                             pool["status"]], dropna=False).ngroup().to_numpy()
        place = np.argsort(cell, kind="stable")
        price, is_round = pool["price"].to_numpy(), pool["round"].to_numpy()
        total = dict.fromkeys(result["observed"], 0)
        for _ in range(reps):
            source = np.lexsort((rng.random(len(pool)), cell))
            new_price, new_round = price.copy(), is_round.copy()
            new_price[place], new_round[place] = price[source], is_round[source]
            for k, v in tally(pool.assign(price=new_price, round=new_round)).items():
                total[k] += v
        result[name] = {k: v / reps for k, v in total.items()}
    return result


def robustness_estimate(d: pd.DataFrame, merged: set, years: list) -> dict:
    """Second route of the sensitivities of verify.py: rises with 13.5% VAT added to new homes under the three
    bulk rules, the stratified rise with value weights (rule R5b) and the share of new and second-hand sales
    that R5b leaves out. d: county, description, year, price, nfmp, bulk_r5b, bulk_r5 (after R3 and R3b)."""
    base, last = years[0], years[-1]
    d = d[d["year"].isin(years) & ~d["nfmp"].fillna(False).astype(bool) & (d["price"] >= 25_000)].copy()
    d["status"] = dwelling_status(d["description"])
    d["area"] = np.where(d["county"] == "Dublin", "Dublin", "Rest of Ireland")
    d["stratum"] = d["county"] + "|" + np.where(d["county"].isin(merged), "All", d["status"].astype(str))
    d["with_vat"] = d["price"] * np.where(d["status"] == "new", 1.135, 1.0)

    def change(t: pd.DataFrame, column: str, by_value: bool = False):
        by = t[t["year"].isin([base, last])].groupby(["stratum", "year"])[column]
        med = by.median().unstack()
        weight = (by.sum() if by_value else by.size()).unstack()[base]
        used = weight.dropna().index
        whole = t.groupby("year")[column].median()
        index = float((weight[used] * med.loc[used, last] / med.loc[used, base]).sum() / weight[used].sum())
        return float(whole[last] / whole[base] - 1), index - 1

    out = {}
    for area in ("Dublin", "Rest of Ireland"):
        mine = d[d["area"] == area]
        result = {"vat": {}}
        for rule, flag in (("none", None), ("R5b", "bulk_r5b"), ("R5", "bulk_r5")):
            kept = mine if flag is None else mine[~mine[flag]]
            raw, strat = change(kept, "with_vat")
            result["vat"][rule] = {"median_change": raw, "stratified_change": strat}
        result["value_weighted_change"] = change(mine[~mine["bulk_r5b"]], "price", by_value=True)[1]
        result["bulk_share"] = {name: float(100 * mine.loc[mine["status"] == key, "bulk_r5b"].mean())
                                for name, key in (("New", "new"), ("Second-hand", "second-hand"))}
        out[area] = result
    return out


def merged_strata(d: pd.DataFrame, years: list, smallest: int = 30) -> set:
    """Counties where new or second-hand has under `smallest` included sales in some year."""
    inc = d[d["year"].isin(years) & ~d["nfmp"].fillna(False).astype(bool) & (d["price"] >= 25_000) & ~d["bulk_r5b"]]
    status = dwelling_status(inc["description"])
    counties = sorted(d["county"].unique())
    cells = inc.groupby([inc["county"], status, inc["year"]]).size()
    full = pd.MultiIndex.from_product([counties, ["new", "second-hand"], years])
    cells = cells.reindex(full, fill_value=0)
    return {c for c in counties if (cells.loc[c] < smallest).any()}


def bulk_diagnostics(df: pd.DataFrame, bulk: pd.DataFrame, exact_excess: pd.Series) -> tuple[str, dict]:
    """Section 8b: what bulk candidates look like, a chance control and median sensitivity."""
    S: dict = {}
    keys = ["sale_date", "price", "county"]

    # Shares by group size, same population and size bins as section 8
    size = bulk["rows"].reindex(pd.MultiIndex.from_frame(df[keys])).to_numpy(dtype=float)
    labels = ["2", "3-5", "6-10", "11-50", ">50"]
    bins = pd.Series(pd.cut(size, [1, 2, 5, 10, 50, np.inf], labels=labels), index=df.index)
    status = dwelling_status(df["description"])
    is_round = vat_aware_round(df["price"], status)
    S["by_size"], table = {}, []
    for lab in labels:
        sel = bins == lab
        rows = int(sel.sum())
        if not rows:
            continue
        groups = int((pd.cut(bulk["rows"], [1, 2, 5, 10, 50, np.inf], labels=labels) == lab).sum())
        share = {"new_pct": pct((status[sel] == "new").sum(), rows),
                 "round_pct": pct(is_round[sel].sum(), rows),
                 "nfmp_pct": pct(df.loc[sel, "nfmp"].fillna(False).sum(), rows)}
        S["by_size"][lab] = {"groups": groups, "rows": rows, **{k: round(float(v), 2) for k, v in share.items()}}
        table.append({"group size": lab, "groups": f"{groups:,}", "rows": f"{rows:,}",
                      "new dwelling %": f"{share['new_pct']:.1f}",
                      "round price %": f"{share['round_pct']:.1f}",
                      "NFMP %": f"{share['nfmp_pct']:.1f}"})
    unmapped = int(status.isna().sum())

    S["round_by_status"], status_table = {}, []
    for st in ("second-hand", "new"):
        sel = status == st
        rows = int(sel.sum())
        naive, aware = pct((df.loc[sel, "price"] % 1000 == 0).sum(), rows), pct(is_round[sel].sum(), rows)
        S["round_by_status"][st] = {"rows": rows, "multiple_1000_pct": round(float(naive), 2),
                                    "round_pct": round(float(aware), 2)}
        status_table.append({"status": st, "rows": f"{rows:,}", "multiple of €1,000 as recorded %": f"{naive:.1f}",
                             "round price %": f"{aware:.1f}"})

    # Control: pairs with same county and price, same day vs exactly 7 days apart.
    # Pairs of rows with different normalised addresses, exact duplicates removed.
    u = df[~exact_excess].dropna(subset=["sale_date", "price"])
    cell = u.groupby(["county", "price", "sale_date"]).size().rename("n").reset_index()
    cell_a = u.groupby(["county", "price", "addr_norm", "sale_date"]).size().rename("n").reset_index()

    def same_day(t: pd.DataFrame) -> int:
        return int((t["n"] * (t["n"] - 1) // 2).sum())

    def week_apart(t: pd.DataFrame) -> int:
        on = [c for c in t.columns if c != "n"]
        later = t.assign(sale_date=t["sale_date"] - pd.Timedelta(days=7))
        m = t.merge(later, on=on, suffixes=("", "_later"))
        return int((m["n"] * m["n_later"]).sum())

    S["control"] = {"same_day_pairs": same_day(cell) - same_day(cell_a),
                    "seven_day_pairs": week_apart(cell) - week_apart(cell_a)}

    # Control restricted to exactly 2 rows: both on one day, or one on each of two days 7 days apart
    v = u.assign(is_round=is_round[u.index].astype(int))
    g = v.groupby(["county", "price", "sale_date"]).agg(
        n=("row_id", "size"), addrs=("addr_norm", "nunique"), addr=("addr_norm", "first"),
        rounds=("is_round", "sum")).reset_index()
    two = g[(g["n"] == 2) & (g["addrs"] == 2)]
    one = g[g["n"] == 1]
    later = one.assign(sale_date=one["sale_date"] - pd.Timedelta(days=7))
    week = one.merge(later, on=["county", "price", "sale_date"], suffixes=("", "_later"))
    week = week[week["addr"] != week["addr_later"]]
    week_rounds = week["rounds"] + week["rounds_later"]
    S["pairs_of_2"], pair_table = {}, []
    for label, k in [("round", 2), ("not round", 0), ("mixed", 1)]:
        same, apart = int((two["rounds"] == k).sum()), int((week_rounds == k).sum())
        S["pairs_of_2"][label] = {"same_day": same, "seven_days": apart}
        pair_table.append({"price class": label, "same day": f"{same:,}", "7 days apart": f"{apart:,}",
                           "chance reference (7 days / 2)": f"{apart / 2:,.0f}",
                           "same day / reference": f"{same / (apart / 2):.1f}" if apart else ""})

    # Sensitivity of annual medians to the bulk rule, after R3, R4 and R6c
    idx = pd.MultiIndex.from_frame(df[keys])
    keep = (~exact_excess & ~df["nfmp"].fillna(False).astype(bool) & ~(df["price"] < 25_000)
            & df["price"].notna() & df["sale_date"].notna())
    criteria = {"none": keep,
                "R5b": keep & ~idx.isin(bulk[bulk["rows"] >= 3].index),
                "R5": keep & ~idx.isin(bulk.index)}
    S["sensitivity"] = {}
    body = ["Round price: second-hand = multiple of €1,000; new (recorded without VAT) = price × 1.135 within "
            "€1 of a multiple of €1,000. The factor is applied to every new dwelling, including those flagged "
            "VAT Exclusive = No and apartments sold from 8 October 2025, when their VAT rate fell to 9%.",
            "\n### Round prices by dwelling status (all rows)", md_table(pd.DataFrame(status_table), index=False),
            "\n### By group size", md_table(pd.DataFrame(table), index=False) if table else "No candidate groups.",
            f"\nDescriptions not mapped to new / second-hand: {unmapped:,} rows.",
            "\n### Control: same county and price",
            "Pairs of rows with different normalised addresses, exact duplicates removed. A single "
            "transaction cannot span two dates, so pairs 7 days apart (same weekday) are coincidences. "
            "By chance alone, same-day pairs should number about **half** the 7-day pairs, not the same: "
            "n sales on one day give n(n−1)/2 pairs, n sales on each of two days give n². Large groups "
            "dominate these totals.", "",
            md_table(pd.DataFrame({"dates": ["same day", "exactly 7 days apart"],
                                   "pairs": [f"{S['control']['same_day_pairs']:,}",
                                             f"{S['control']['seven_day_pairs']:,}"]}), index=False),
            "\n### Control restricted to exactly 2 rows",
            "Same day: county, price and date with exactly 2 rows. 7 days apart: one row on a date and one "
            "7 days later, each the only row of its county, price and date. Different addresses, exact "
            "duplicates removed; mixed = one price round and the other not. The chance reference assumes "
            "independent sales at the same rate on both dates, so it is approximate: daily volume varies, which "
            "raises same-day pairs, so the reference is likely too low and the ratio too high.", "",
            md_table(pd.DataFrame(pair_table), index=False),
            "\n### Sensitivity of annual median price (€) to the bulk rule",
            "Rows excluded in all three columns: exact duplicates (R3), NFMP (R4) and price < €25,000 (R6c). "
            "Bulk groups are those of section 8. Max diff % = highest of the three medians over the lowest, minus 1."]
    for area, mask in [("national", pd.Series(True, index=df.index)), ("dublin", df["county"] == "Dublin")]:
        med = pd.DataFrame({k: df[v & mask].groupby("year")["price"].median() for k, v in criteria.items()})
        med["max_diff_pct"] = (med[["none", "R5b", "R5"]].max(axis=1) / med[["none", "R5b", "R5"]].min(axis=1) - 1) * 100
        rows = []
        for y, r in med.iterrows():
            S["sensitivity"].setdefault(str(int(y)), {})[area] = {k: float(r[k]) for k in med.columns}
            rows.append({"year": str(int(y)), "no bulk rule": f"{r['none']:,.0f}", "R5b (>=3)": f"{r['R5b']:,.0f}",
                         "R5 (>=2)": f"{r['R5']:,.0f}", "max diff %": f"{r['max_diff_pct']:.1f}"})
        body += [f"\n#### {area.title()}", md_table(pd.DataFrame(rows), index=False),
                 f"\nLargest max diff, {area.title()}: {med['max_diff_pct'].max():.1f}%"]
    return "\n".join(body), S


def profile(csv_path: Path, today: dt.date) -> tuple[str, dict]:
    df, meta = load_ppr(csv_path)
    enc = meta["encoding"]
    n = len(df)
    S: dict = {"rows": n, "csv": str(csv_path.name)}
    out = [f"# PPR raw profiling\n\nGenerated {dt.datetime.now().isoformat(timespec='seconds')} "
           f"by `script/profile_raw.py` from `{csv_path.name}` ({n:,} data rows).\n"
           "Addresses are not reproduced; `row_id` = data-row number in the CSV.\n"]

    # ---- 1. File, encoding, headers ---------------------------------------
    body = [f"- Encoding detected: **{enc.encoding}** (UTF-8 BOM: {enc.has_utf8_bom}; "
            f"bytes >= 0x80: {enc.bytes_ge_0x80:,}; byte 0x80 = cp1252 euro: {enc.euro_bytes_cp1252:,})"]
    body += [f"- Note: {x}" for x in enc.notes]
    body.append(f"- Headers in file: {meta['original_headers']}")
    body.append(f"- Mapping: {meta['header_mapping']}")
    body.append(f"- Unmapped headers: {meta['unmapped_headers'] or 'none'}")
    body.append(f"- Optional columns absent: {meta['missing_optional'] or 'none'}")
    S["encoding"] = enc.encoding
    S["headers"] = meta["original_headers"]
    out.append(section("1. File, encoding and headers", "\n".join(body)))

    # ---- 2. Date and price formats ----------------------------------------
    bad_date = df["sale_date"].isna()
    p = df["price_raw"]
    fmt = pd.Series("other", index=df.index)
    fmt[p.str.fullmatch(r"€\d{1,3}(,\d{3})*\.\d{2}")] = "€#,###.## (euro sign, thousands comma, 2 decimals)"
    fmt[p.str.fullmatch(r"\u0080\d{1,3}(,\d{3})*\.\d{2}")] = "\\x80#,###.## (cp1252 euro read as latin-1)"
    fmt[p.str.fullmatch(r"\d{1,3}(,\d{3})*\.\d{2}")] = "#,###.## (no euro sign)"
    fmt[p.str.fullmatch(r"\d+(\.\d+)?")] = "plain number"
    fmt[p.str.strip() == ""] = "empty"
    fmt_counts = fmt.value_counts().rename("rows").to_frame()
    other_examples = p[fmt == "other"].drop_duplicates().head(10).tolist()
    body = [f"- Dates not matching dd/mm/yyyy: **{bad_date.sum():,}**"
            + (f" (examples: {df.loc[bad_date, 'date_raw'].head(5).tolist()})" if bad_date.any() else ""),
            f"- Sale date range: {df['sale_date'].min():%Y-%m-%d} .. {df['sale_date'].max():%Y-%m-%d}",
            f"- Sale dates after profiling date ({today}): {(df['sale_date'].dt.date > today).sum():,}",
            f"- Sale dates before 2010-01-01: {(df['sale_date'] < '2010-01-01').sum():,}",
            f"- Prices that failed to parse: **{df['price'].isna().sum():,}**",
            "", "Price string formats:", "", md_table(fmt_counts, floatfmt="{:,.0f}")]
    if other_examples:
        body.append(f"\nExamples of 'other' price strings: {other_examples}")
    S["bad_dates"] = int(bad_date.sum())
    S["bad_prices"] = int(df["price"].isna().sum())
    S["price_formats"] = fmt_counts["rows"].to_dict()
    out.append(section("2. Date and price formats", "\n".join(body)))

    df["year"] = df["sale_date"].dt.year.astype("Int64")

    # ---- 3. Rows by year and county ---------------------------------------
    by_year = df.groupby("year").size().rename("rows").to_frame()
    by_county = df.groupby("county").size().rename("rows").sort_values(ascending=False).to_frame()
    yc = df.pivot_table(index="county", columns="year", values="row_id", aggfunc="count", fill_value=0)
    S["rows_by_year"] = {int(k): int(v) for k, v in by_year["rows"].items()}
    S["rows_by_county"] = by_county["rows"].to_dict()
    # Newest plausible sale date (future-dated rows are data errors, reported in section 2)
    last = df.loc[df["sale_date"].dt.date <= today, "sale_date"].max()
    # 15 whole calendar months, ending no later than the month before the profiling date
    end = min(last.to_period("M"), pd.Period(today, freq="M") - 1)
    months = pd.period_range(end=end, periods=15, freq="M")
    recent = (df["sale_date"].dt.to_period("M").value_counts().reindex(months, fill_value=0)
              .rename("rows").rename_axis("sale_date").to_frame())
    S["recent_months"] = {str(k): int(v) for k, v in recent["rows"].items()}
    body = ["### By year", md_table(by_year, floatfmt="{:,.0f}"),
            "\n### By county", md_table(by_county, floatfmt="{:,.0f}"),
            "\n### County x year", md_table(yc, floatfmt="{:,.0f}"),
            "\n### Last 15 whole calendar months by sale month (filing lag: recent months fill in over time)",
            md_table(recent, floatfmt="{:,.0f}")]
    out.append(section("3. Rows by year and county", "\n".join(body)))

    # ---- 4. Categorical values (incl. Irish text) -------------------------
    body = []
    S["categoricals"] = {}
    for c in CATEGORICAL:
        if c not in df.columns:
            body.append(f"### `{c}`\n\nColumn absent.\n")
            continue
        vc = df[c].value_counts(dropna=False)
        t = vc.rename("rows").to_frame()
        t["non_ascii"] = [any(ord(ch) > 127 for ch in str(v)) for v in t.index]
        t["irish_hint"] = [bool(IRISH_HINTS.search(str(v))) for v in t.index]
        t.index = [repr(v) for v in t.index]
        body.append(f"### `{c}` ({len(vc)} distinct)\n\n" + md_table(t, floatfmt="{:,.0f}"))
        S["categoricals"][c] = {str(k): int(v) for k, v in vc.items()}
    # Description of property by year (to see if labels change over time)
    dy = df.pivot_table(index="description", columns="year", values="row_id", aggfunc="count", fill_value=0)
    dy.index = [repr(v) for v in dy.index]
    body.append("### `description` x year\n\n" + md_table(dy, floatfmt="{:,.0f}"))
    # Postal code distincts (can be long; show top 40)
    if "postal_code" in df.columns:
        pc = df["postal_code"].value_counts().head(40).rename("rows").to_frame()
        pc.index = [repr(v) for v in pc.index]
        body.append(f"### `postal_code` (top 40 of {df['postal_code'].nunique()} distinct)\n\n"
                    + md_table(pc, floatfmt="{:,.0f}"))
    out.append(section("4. Categorical values (incl. possible Irish-language text)", "\n\n".join(body)))

    # ---- 5. Coverage by year ----------------------------------------------
    cov = pd.DataFrame({"rows": df.groupby("year").size()})
    for c in ["postal_code", "eircode", "size_desc"]:
        if c in df.columns:
            filled = df[c].str.strip() != ""
            cov[f"{c}_filled_%"] = df[filled].groupby("year").size().reindex(cov.index, fill_value=0) / cov["rows"] * 100
    if "postal_code" in df.columns:
        dub = df["county"].str.strip().str.lower() == "dublin"
        cov["postal_code_filled_%_dublin"] = (
            df[dub & (df["postal_code"].str.strip() != "")].groupby("year").size()
            .reindex(cov.index, fill_value=0) / df[dub].groupby("year").size().reindex(cov.index) * 100)
        cov["postal_code_filled_%_outside_dublin"] = (
            df[~dub & (df["postal_code"].str.strip() != "")].groupby("year").size()
            .reindex(cov.index, fill_value=0) / df[~dub].groupby("year").size().reindex(cov.index) * 100)
    S["coverage_by_year"] = json.loads(cov.round(2).to_json(orient="index"))
    out.append(section("5. Coverage of Postal Code / Eircode / Property Size Description by year",
                       md_table(cov)))

    # ---- 6. NFMP and VAT by year ------------------------------------------
    g = df.groupby("year")
    flags = pd.DataFrame({
        "rows": g.size(),
        "nfmp_yes_%": g["nfmp"].apply(lambda s: pct((s == True).sum(), len(s))),  # noqa: E712
        "nfmp_unexpected": g["nfmp"].apply(lambda s: int(s.isna().sum())),
        "vat_excl_yes_%": g["vat_excl"].apply(lambda s: pct((s == True).sum(), len(s))),  # noqa: E712
        "vat_excl_unexpected": g["vat_excl"].apply(lambda s: int(s.isna().sum())),
    })
    cross = pd.crosstab(df["description"], df["vat_excl_raw"], dropna=False)
    cross.index = [repr(v) for v in cross.index]
    S["flags_by_year"] = json.loads(flags.round(3).to_json(orient="index"))
    out.append(section("6. Not Full Market Price and VAT Exclusive by year",
                       md_table(flags) + "\n\n### Description of property x VAT Exclusive\n\n"
                       + md_table(cross, floatfmt="{:,.0f}")))

    # ---- 7. Duplicates -----------------------------------------------------
    raw_cols = [c for c in df.columns if c in
                ("date_raw", "address", "postal_code", "eircode", "county", "price_raw",
                 "nfmp_raw", "vat_excl_raw", "description", "size_desc")]
    exact_mask = df.duplicated(subset=raw_cols, keep=False)
    exact_excess = int(df.duplicated(subset=raw_cols, keep="first").sum())
    df["addr_norm"] = normalise_address(df["address"])
    k1 = ["sale_date", "county", "price", "addr_norm"]
    nd1_mask = df.duplicated(subset=k1, keep=False) & ~exact_mask
    nd1_excess = int(df.duplicated(subset=k1, keep="first").sum()) - exact_excess
    # Same normalised address & price, different dates within 30 days
    s2 = df[["row_id", "addr_norm", "price", "sale_date"]].dropna().sort_values(["addr_norm", "price", "sale_date"])
    same = (s2["addr_norm"].eq(s2["addr_norm"].shift()) & s2["price"].eq(s2["price"].shift()))
    gap = (s2["sale_date"] - s2["sale_date"].shift()).dt.days
    nd2_pairs = int((same & (gap > 0) & (gap <= 30)).sum())
    # Same normalised address & date, different price
    s3 = df.dropna(subset=["sale_date"]).groupby(["addr_norm", "sale_date"])["price"].nunique()
    nd3_groups = int((s3 > 1).sum())
    S["duplicates"] = {"exact_rows_in_groups": int(exact_mask.sum()), "exact_excess_rows": exact_excess,
                       "nd1_rows": int(nd1_mask.sum()), "nd1_excess_rows": int(nd1_excess),
                       "nd2_pairs_same_addr_price_within_30d": nd2_pairs,
                       "nd3_groups_same_addr_date_diff_price": nd3_groups}
    body = [
        "| Check | Result |", "|---|---|",
        f"| Exact duplicates: rows in duplicate groups (all raw columns identical) | {int(exact_mask.sum()):,} |",
        f"| Exact duplicates: excess rows (would be removed keeping one) | {exact_excess:,} |",
        f"| Near-dup A: same date, county, price, normalised address; raw text differs: rows | {int(nd1_mask.sum()):,} |",
        f"| Near-dup A: excess rows | {nd1_excess:,} |",
        f"| Near-dup B: same normalised address and price, dates 1-30 days apart: pairs | {nd2_pairs:,} |",
        f"| Near-dup C: same normalised address and date, different prices: groups | {nd3_groups:,} |",
        "",
        "Normalised address = upper case, non-alphanumerics to spaces, whitespace collapsed. "
        "B and C are candidates for amended returns or data-entry errors; they need manual review "
        "before any rule is applied.",
    ]
    out.append(section("7. Duplicates (exact and near)", "\n".join(body)))

    # ---- 8. Possible bulk sales -------------------------------------------
    bk = df.dropna(subset=["sale_date", "price"]).groupby(["sale_date", "price", "county"]).agg(
        rows=("row_id", "size"), addrs=("addr_norm", "nunique"),
        nfmp=("nfmp", lambda s: int((s == True).sum())), first_row=("row_id", "min"))  # noqa: E712
    bulk = bk[(bk["rows"] >= 2) & (bk["addrs"] >= 2)].copy()
    bulk_rows = int(bulk["rows"].sum())
    bins = pd.cut(bulk["rows"], [1, 2, 5, 10, 50, np.inf], labels=["2", "3-5", "6-10", "11-50", ">50"])
    dist = bulk.groupby(bins, observed=False).agg(groups=("rows", "size"), rows=("rows", "sum"))
    dist.index.name = "group size"
    top = bulk.sort_values("rows", ascending=False).head(15).reset_index()
    top["sale_date"] = top["sale_date"].dt.strftime("%Y-%m-%d")
    bulk_year = bulk.reset_index().assign(year=lambda d: d["sale_date"].dt.year).groupby("year")["rows"].sum()
    S["bulk"] = {"groups": int(len(bulk)), "rows": bulk_rows,
                 "rows_in_groups_ge3": int(bulk.loc[bulk["rows"] >= 3, "rows"].sum()),
                 "by_size": json.loads(dist.to_json(orient="index"))}
    body = [f"Definition: same sale date, same price and same county, with **at least 2 distinct "
            f"normalised addresses**. Groups: **{len(bulk):,}**; rows involved: **{bulk_rows:,}** "
            f"({pct(bulk_rows, n):.2f}% of all rows).",
            "",
            "Caveat: two unrelated homes can sell for the same round price on the same day in a big "
            "county (e.g. Dublin at €350,000). Groups of 2 are therefore weak evidence; groups of 3+ "
            "and high prices are stronger evidence of a single multi-unit transaction.",
            "", "### By group size", md_table(dist, floatfmt="{:,.0f}"),
            "\n### Rows in candidate groups by year", md_table(bulk_year.rename("rows").to_frame(), floatfmt="{:,.0f}"),
            "\n### 15 largest groups", md_table(top, index=False, floatfmt="{:,.0f}")]
    out.append(section("8. Possible bulk (multi-unit) sales", "\n".join(body)))
    df["bulk_candidate"] = df.set_index(["sale_date", "price", "county"]).index.isin(bulk.index)
    diag_body, S["bulk_diag"] = bulk_diagnostics(df, bulk, df.duplicated(subset=raw_cols, keep="first"))
    # R3b keeps one row per key: a copy flagged NFMP if there is one, else the first in the file.
    exact_excess_mask = df.duplicated(subset=raw_cols, keep="first")
    ordered = df[~exact_excess_mask].sort_values("nfmp", key=lambda s: ~s.fillna(False).astype(bool),
                                                 kind="stable")
    r3b = (ordered.duplicated(subset=k1, keep="first")
           .reindex(df.index, fill_value=False).astype(bool))
    deduped = df[~exact_excess_mask & ~r3b]
    S["chance"] = chance = chance_estimate(deduped)
    names = {"round_pairs": "groups of exactly 2, both prices round",
             "not_round_pairs": "groups of exactly 2, neither price round", "pairs": "groups of exactly 2",
             "groups_of_3": "groups of exactly 3", "rows_3plus": "rows in groups of 3 or more"}
    chance_table = [{"": names[k], "observed": f"{v:,}",
                     "by chance, all rows shuffled": f"{chance['all'][k]:,.0f}",
                     "by chance, groups of 3+ left out": f"{chance['without_3plus'][k]:,.0f}"}
                    for k, v in chance["observed"].items()]
    diag_body += ("\n\n### Groups expected by chance\n"
                  "Records after R3 and R3b. Groups: same date, price and county with different addresses. "
                  "Prices are shuffled among the records of the same county, month and dwelling status "
                  "(mean of 20 shuffles). This assumes that, within a county, month and status, which price "
                  "falls on which day is arbitrary.\n\n" + md_table(pd.DataFrame(chance_table), index=False))
    group = deduped.groupby(["sale_date", "price", "county"])
    size, addrs = group["row_id"].transform("size"), group["addr_norm"].transform("nunique")
    flagged = deduped.assign(year=deduped["sale_date"].dt.year, bulk_r5b=(size >= 3) & (addrs >= 2),
                             bulk_r5=(size >= 2) & (addrs >= 2))
    years = list(range(2015, 2026))
    if {2015, 2025} <= set(flagged["year"].dropna()) and (flagged["county"] == "Dublin").any():
        S["robustness"] = robustness_estimate(flagged, merged_strata(flagged, years), years)
    out.append(section("8b. Bulk-sale diagnostics", diag_body))

    # ---- 9. Extreme prices -------------------------------------------------
    q = df.groupby("year")["price"].quantile([0.001, 0.01, 0.5, 0.99, 0.999]).unstack()
    q.columns = ["P0.1", "P1", "P50", "P99", "P99.9"]
    q["min"] = df.groupby("year")["price"].min()
    q["max"] = df.groupby("year")["price"].max()
    thr = pd.DataFrame(index=q.index)
    for t in LOW_THRESHOLDS:
        thr[f"< €{t:,}"] = df[df["price"] < t].groupby("year").size().reindex(q.index, fill_value=0)
    for t in HIGH_THRESHOLDS:
        thr[f"> €{t:,}"] = df[df["price"] > t].groupby("year").size().reindex(q.index, fill_value=0)
    cols = ["row_id", "sale_date", "county", "price", "description", "nfmp_raw", "bulk_candidate"]
    lo = df.nsmallest(15, "price")[cols].copy()
    hi = df.nlargest(15, "price")[cols].copy()
    for t in (lo, hi):
        t["sale_date"] = t["sale_date"].dt.strftime("%Y-%m-%d")
    low_nfmp = df[df["price"] < 10_000]["nfmp"].eq(True).mean() * 100 if (df["price"] < 10_000).any() else float("nan")
    S["extremes"] = {"lt": {str(t): int((df["price"] < t).sum()) for t in LOW_THRESHOLDS},
                     "gt": {str(t): int((df["price"] > t).sum()) for t in HIGH_THRESHOLDS}}
    body = ["### Percentiles by year (€)", md_table(q, floatfmt="{:,.0f}"),
            "\n### Rows beyond thresholds by year", md_table(thr, floatfmt="{:,.0f}"),
            f"\nShare of rows under €10,000 flagged Not Full Market Price: {low_nfmp:.1f}%",
            "\n### 15 lowest prices", md_table(lo, index=False, floatfmt="{:,.0f}"),
            "\n### 15 highest prices", md_table(hi, index=False, floatfmt="{:,.0f}")]
    out.append(section("9. Extreme prices (both tails)", "\n".join(body)))

    # ---- 10. Candidate rule impact ----------------------------------------
    cutoff = (last.to_period("M") - 1).to_timestamp()  # first day of the month before the latest
    # Approved sequence: R1, R2, R3, R3b, R4, R5b, R6c (R7 is reported, never excluded).
    # R3b and the bulk groups are formed on what is left after the previous de-duplication,
    # so that a repeated copy never adds to a group.
    sizes = deduped.groupby(["sale_date", "price", "county"]).agg(rows=("row_id", "size"),
                                                                  addrs=("addr_norm", "nunique"))
    keys3 = df.set_index(["sale_date", "price", "county"]).index
    r5b_seq = pd.Series(keys3.isin(sizes[(sizes["rows"] >= 3) & (sizes["addrs"] >= 2)].index), index=df.index)
    rules = [
        ("R1 unparseable date or price", df["sale_date"].isna() | df["price"].isna()),
        ("R2 sale date before 2010 or after profiling date", (df["sale_date"] < "2010-01-01") | (df["sale_date"].dt.date > today)),
        ("R3 exact duplicate (excess copies)", exact_excess_mask),
        ("R3b near-duplicate A: same date, county, price, normalised address (excess)", r3b),
        ("R4 Not Full Market Price = Yes", df["nfmp"] == True),  # noqa: E712
        ("R5 bulk candidate (same date+price+county, >=2 addresses)", df["bulk_candidate"]),
        ("R5b bulk candidate, group size >= 3", pd.Series(df.set_index(["sale_date", "price", "county"]).index.isin(bulk[bulk["rows"] >= 3].index), index=df.index)),
        ("R6 price < €10,000", df["price"] < 10_000),
        ("R6b price < €30,000", df["price"] < 30_000),
        ("R6c price < €25,000 (CSO market-sale floor)", df["price"] < 25_000),
        ("R7 price > €5,000,000", df["price"] > 5_000_000),
        ("R8 sale in the latest 2 months of data (incomplete, filing lag)", df["sale_date"] >= cutoff),
        ("R9 unexpected NFMP/VAT flag value", df["nfmp"].isna() | df["vat_excl"].isna()),
    ]
    imp = pd.DataFrame({"rows": [int(m.fillna(False).sum()) for _, m in rules]},
                       index=[r for r, _ in rules])
    imp["% of all"] = imp["rows"] / n * 100
    # Sequential application of the approved rules. R8 is shown separately.
    by_id = {name.split()[0]: (name, m) for name, m in rules}
    remaining = pd.Series(True, index=df.index)
    seq = []
    for rid in ("R1", "R2", "R3", "R3b", "R4", "R5b", "R6c"):
        name, m = by_id[rid]
        if rid == "R5b":
            m = r5b_seq
        hit = remaining & m.fillna(False)
        seq.append((name, int(hit.sum())))
        remaining &= ~m.fillna(False)
    seq_df = pd.DataFrame(seq, columns=["rule (applied in order)", "rows removed at this step"])
    S["rule_impact"] = imp["rows"].to_dict()
    S["rule_sequential"] = dict(seq)
    S["rows_after_price_rules"] = int(remaining.sum())
    S["r7_in_remaining"] = int((remaining & (df["price"] > 5_000_000)).sum())
    body = ["Rows each candidate rule would touch (rules overlap; nothing is applied here):", "",
            md_table(imp, floatfmt="{:,.2f}"),
            "\nApproved rules applied in sequence (R1, R2, R3, R3b, R4, R5b, R6c). In this table the R5b "
            "groups are formed after R3 and R3b (the table above forms them on all rows):", "",
            md_table(seq_df, index=False),
            f"\nRows remaining for price measures: **{int(remaining.sum()):,}** of {n:,}."
            f" R8 cutoff: sales on or after {cutoff:%Y-%m-%d}.",
            f"\nR7 (not excluded): {S['r7_in_remaining']:,} of the remaining rows have price > €5,000,000."]
    out.append(section("10. Impact of cleaning rules", "\n".join(body)))

    return "\n".join(out), S


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=Path, default=PPR_CSV_DEFAULT)
    ap.add_argument("--out", type=Path, default=DOCS_DIR / "profiling.md")
    ap.add_argument("--today", type=str, default=None, help="override profiling date (YYYY-MM-DD)")
    args = ap.parse_args()
    if not args.csv.exists():
        print(f"[FAIL] {args.csv} not found. Run script/download_data.py first.")
        return 1
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    md, summary = profile(args.csv, today)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(md, encoding="utf-8")
    summ_path = args.out.with_name(args.out.stem + "_summary.json")
    summ_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"[OK] {args.out} and {summ_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Self-contained tests on synthetic data (no network, no real data).

Run: python script/tests/test_pipeline.py
Expected values are fixed in synthetic.EXPECTED before the code is run.
Includes deliberately broken inputs that must make the validators fail.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import common  # noqa: E402
import download_data as dl  # noqa: E402
import synthetic as syn  # noqa: E402

TODAY = dt.date(2026, 12, 3)
results: list[tuple[str, bool, str]] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    results.append((name, bool(cond), detail))


def expect_fail(name: str, fn) -> None:
    try:
        fn()
    except dl.CheckError as e:
        check(name, True, f"failed as expected: {e}")
    else:
        check(name, False, "did NOT fail")


def table_rows(text: str, start: str) -> list[list[str]]:
    """Cells of the first markdown table after `start` (header first, no separator)."""
    rows = []
    for line in text.split(start, 1)[1].splitlines():
        if line.startswith("|"):
            if not line.startswith("|---"):
                rows.append([c.strip() for c in line.strip()[1:-1].split("|")])
        elif rows:
            break
    return rows


def new_tests(tmp: Path) -> None:
    import pandas as pd
    import profile_raw
    import contrast_official as co
    X = syn.EXPECTED_DIAG

    # a. manifest paths are POSIX
    root = tmp / "root"
    raw = root / "data" / "raw"; raw.mkdir(parents=True)
    z = raw / "PPR-ALL.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.write(syn.write_ppr_csv(tmp / "m.csv"), "PPR-ALL.csv")
    old_root = dl.ROOT
    dl.ROOT = root
    try:
        chk = dl.validate_ppr_zip(z, raw, TODAY)
        ent = dl.entry("PPR", None, z, chk, None)
    finally:
        dl.ROOT = old_root
    paths = [ent["path"], chk["extracted_csv"]]
    check("manifest: no backslash in any path", not any("\\" in p for p in paths), str(paths))
    check("manifest: POSIX relative paths", paths == ["data/raw/PPR-ALL.zip", "data/raw/PPR-ALL.csv"], str(paths))

    # b. last 15 whole calendar months
    rec = syn.write_rows(tmp / "recent.csv", [syn._row(d, f"{i} R St", "Cork", 100_000)
                                              for i, d in enumerate(syn.RECENT_DATES)])
    _, S = profile_raw.profile(rec, dt.date(2026, 12, 4))
    got, E = S.get("recent_months", {}), syn.EXPECTED_RECENT
    keys = list(got)
    check("recent: 15 whole months 2025-09..2026-11",
          len(keys) == E["months"] and keys[:1] == [E["first"]] and keys[-1:] == [E["last"]], str(keys))
    check("recent: counts per month", {k: v for k, v in got.items() if v} == E["nonzero"]
          and sum(got.values()) == E["total"], str(got))

    # c. and d. rules and bulk diagnostics
    diag = syn.write_rows(tmp / "diag.csv", syn.diag_rows())
    md, S = profile_raw.profile(diag, dt.date(2026, 12, 4))
    short = lambda d: {k.split()[0]: v for k, v in d.items()}
    alone = short(S["rule_impact"])
    check("rules: each rule alone", {k: alone.get(k) for k in X["alone"]} == X["alone"], str(alone))
    seq = short(S["rule_sequential"])
    check("rules: approved sequence, without R7", seq == X["sequence"], str(seq))
    check("rules: R7 reported, not excluded", S.get("r7_in_remaining") == X["r7_not_excluded"]
          and S["rows_after_price_rules"] == X["rows_after_price_rules"],
          f"{S.get('r7_in_remaining')} {S['rows_after_price_rules']}")
    check("extremes: < 25,000 column", S["extremes"]["lt"].get("25000") == X["lt_25000"], str(S["extremes"]["lt"]))
    B = S.get("bulk_diag", {})
    check("8b: section present", "## 8b. Bulk-sale diagnostics" in md)
    by = B.get("by_size", {})
    for size, exp in X["by_size"].items():
        check(f"8b: shares for group size {size}", by.get(size) == exp, str(by.get(size)))
    ctl = B.get("control", {})
    check("8b: same-day pairs", ctl.get("same_day_pairs") == X["same_day_pairs"], str(ctl))
    check("8b: 7-day pairs", ctl.get("seven_day_pairs") == X["seven_day_pairs"], str(ctl))
    for area in ("national", "dublin"):
        r = B.get("sensitivity", {}).get("2020", {}).get(area, {})
        got = (r.get("none"), r.get("R5b"), r.get("R5"), round(r.get("max_diff_pct", -1), 2))
        check(f"8b: sensitivity 2020 {area}", got == X[f"sens_2020_{area}"], str(got))
    st = common.dwelling_status(pd.Series([syn.NEW, syn.SECOND, syn.IRISH, syn.IRISH_NEW,
                                           syn.IRISH_NEW_MANGLED, "Something else"])) \
        if hasattr(common, "dwelling_status") else pd.Series(dtype=object)
    check("status: explicit mapping, unknown stays missing",
          list(st.iloc[:5]) == ["new", "second-hand", "second-hand", "new", "new"] and pd.isna(st.iloc[5]),
          str(list(st)))

    # e. contrast blocks A (< 25,000) and D
    out = tmp / "contrast_new"; out.mkdir()
    co.PPR_CSV_DEFAULT = syn.write_rows(tmp / "contrast.csv", syn.contrast_rows())
    co.REF_DIR = tmp / "ref"
    co.DOCS_DIR = out
    rc = co.main()
    txt = (out / "contrast.md").read_text(encoding="utf-8") if rc == 0 else ""
    a = table_rows(txt, "## A.")
    col = "PPR excl. NFMP, price < €25,000"
    got = {r[0]: r[a[0].index(col)] for r in a[1:]} if a and col in a[0] else {}
    check("contrast A: rows below 25,000", {k: got.get(k) for k in syn.EXPECTED_A_LT25K} == syn.EXPECTED_A_LT25K,
          str(got)[:100])
    has_d = "## D." in txt
    d = table_rows(txt.split("## D.", 1)[1], "### National") if has_d else []
    byyear = {r[0]: r for r in d}
    check("contrast D: national 2015", byyear.get("2015") == syn.EXPECTED_D_2015, str(byyear.get("2015")))
    check("contrast D: x1.135 up to 2024 only", byyear.get("2024", [""] * 9)[7] != ""
          and byyear.get("2025", ["x"] * 9)[7:] == ["", ""], str(byyear.get("2025")))
    dtxt = txt.split("## D.", 1)[1] if has_d else ""
    check("contrast F: the three bulk-sale rules against both CSO medians", "## F." in txt and all(
        s in txt.split("## F.")[-1] for s in ("no bulk rule", "R5b", "R5 ", "CSO all buyers", "CSO households")))
    check("contrast D: VAT warning", all(s in dtxt for s in ("13.5%", "9%", "8 October 2025")))


def fix_tests(tmp: Path) -> None:
    import profile_raw
    import contrast_official as co

    # ---- download_data: staging, failed manifest, --ppr-file onto itself
    root = tmp / "dlroot"
    raw, ref = root / "data" / "raw", root / "data" / "ref"
    raw.mkdir(parents=True); ref.mkdir(parents=True)
    src = tmp / "dlsrc"; src.mkdir()
    syn.write_cso(src)

    def zipped(rows, name):
        c = syn.write_rows(src / f"{name}.csv", rows)
        with zipfile.ZipFile(src / f"{name}.zip", "w") as z:
            z.write(c, "PPR-ALL.csv")
        return (src / f"{name}.zip").read_bytes()

    zip1, zip2 = zipped(syn.ppr_rows(), "one"), zipped(syn.contrast_rows(), "two")
    h9 = (src / "HPM09.json").read_bytes()
    good = {"PPR": zip1, "HPM09": h9, "HPQ01": h9, "HPM02": (src / "HPM02.json").read_bytes(),
            "HPA02": (src / "HPA02.json").read_bytes(), "HPM05": h9}
    served = dict(good)

    def fake_fetch(url, dest, timeout=300):
        key = "PPR" if url == dl.PPR_URL else url.split("ReadDataset/")[1].split("/")[0]
        if served[key] is None:
            raise OSError("network down")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(served[key])
        return {}

    names = ("ROOT", "RAW_DIR", "REF_DIR", "MANIFEST", "fetch")
    old = {k: getattr(dl, k) for k in names}
    dl.ROOT, dl.RAW_DIR, dl.REF_DIR, dl.fetch = root, raw, ref, fake_fetch
    dl.MANIFEST = root / "data" / "manifest.json"
    failed = root / "data" / "manifest.failed.json"

    def snapshot():
        return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*")
                if p.is_file() and p.name != "manifest.failed.json"}

    def run(argv):
        try:
            return dl.main(argv, today=TODAY)
        except Exception as e:  # noqa: BLE001 - a crash is a test failure, not an abort
            return f"{type(e).__name__}: {e}"

    try:
        rc = run([])
        before = snapshot()
        man = json.loads(before.get("data/manifest.json", b'{"files": []}'))
        check("download ok: rc 0, 7 files, final paths", rc == 0 and len(man["files"]) == 7
              and man["files"][0]["path"] == "data/raw/PPR-ALL.zip"
              and man["files"][1]["path"] == "data/raw/PPR-ALL.csv" and len(before) == 8 and not failed.exists(),
              f"rc={rc} files={len(man['files'])} on disk={len(before)}")
        for label, key, payload in [("HTML instead of zip", "PPR", b"<!DOCTYPE html><html></html>"),
                                    ("truncated CSO table", "HPA02", good["HPA02"][:200]),
                                    ("network error", "HPM05", None)]:
            failed.unlink(missing_ok=True)
            served.clear(); served.update(good); served["PPR"] = zip2; served[key] = payload
            rc = run([])
            after = snapshot()
            changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
            check(f"download fails ({label}): rc 1, nothing replaced", rc == 1 and not changed,
                  f"rc={rc} changed={changed}")
            err = json.loads(failed.read_text(encoding="utf-8"))["errors"] if failed.exists() else []
            check(f"download fails ({label}): manifest.failed.json", len(err) == 1 and key in err[0], str(err)[:80])
        check("verify-only passes after the failed runs", run(["--verify-only"]) == 0)
        served.clear(); served.update(good)
        zp = raw / "PPR-ALL.zip"
        zbytes = zp.read_bytes() if zp.exists() else zip1
        rc = run(["--ppr-file", str(raw / "PPR-ALL.zip")])
        man = (json.loads(dl.MANIFEST.read_text(encoding="utf-8")) if dl.MANIFEST.exists()
               else {"files": [{"url": None}]})
        check("--ppr-file on the target file itself: rc 0, zip and its entry unchanged", rc == 0
              and zp.exists() and zp.read_bytes() == zbytes and man["files"][0]["url"] == dl.PPR_URL,
              f"rc={rc}")
        check("success removes the stale failed manifest", not failed.exists())
    finally:
        for k, v in old.items():
            setattr(dl, k, v)

    # ---- contrast: complete years, blank lines, block E
    out = tmp / "contrast_fix"; out.mkdir()
    co.PPR_CSV_DEFAULT = syn.write_rows(tmp / "contrast_e.csv", syn.contrast_rows())
    co.REF_DIR = tmp / "ref"
    co.DOCS_DIR = out

    def report(today):
        try:
            rc = co.main(today=today)
        except TypeError:
            return ""
        return (out / "contrast.md").read_text(encoding="utf-8") if rc == 0 else ""

    for today, last in [(dt.date(2026, 4, 1), "2024"), (dt.date(2026, 4, 2), "2025")]:
        txt = report(today)
        got = table_rows(txt, "## A.")[-1][0] if txt else None
        check(f"contrast run on {today}: last complete year {last}", got == last, str(got))
    txt = report(dt.date(2026, 12, 4))
    check("contrast: completeness criterion documented", "1 April" in txt and "44 days" in txt)
    lines = txt.splitlines()
    bad = [l for i, l in enumerate(lines) if l.startswith("## ") and i and lines[i - 1] != ""]
    check("contrast: blank line before every section", bool(txt) and not bad, str(bad)[:100])
    e = table_rows(txt, "## E.") if "## E." in txt else []
    cols = [e[0].index(c) for c in syn.E_COLUMNS] if e and set(syn.E_COLUMNS) <= set(e[0]) else []
    rows = {r[0]: [r[i] for i in cols] for r in e[1:]}
    for y, exp in syn.EXPECTED_E.items():
        check(f"contrast E: {y}", rows.get(y) == exp, str(rows.get(y)))

    # ---- 8b: VAT-aware rounding and groups of exactly 2
    md, S = profile_raw.profile(syn.write_rows(tmp / "round.csv", syn.round_rows()), dt.date(2026, 12, 4))
    B = S["bulk_diag"]
    for st, exp in syn.EXPECTED_ROUND_STATUS.items():
        r = B.get("round_by_status", {}).get(st, {})
        got = (r.get("rows"), r.get("multiple_1000_pct"), r.get("round_pct"))
        check(f"8b: rounding, {st}", got == exp, str(got))
    for cls, exp in syn.EXPECTED_PAIRS2.items():
        r = B.get("pairs_of_2", {}).get(cls, {})
        got = (r.get("same_day"), r.get("seven_days"))
        check(f"8b: groups of 2, {cls}", got == exp, str(got))


def phase1_tests(tmp: Path) -> None:
    import csv as _csv
    import hashlib
    import profile_raw

    # approved sequence
    _, S = profile_raw.profile(syn.write_rows(tmp / "seq.csv", syn.seq_rows()), dt.date(2026, 12, 4))
    X = syn.EXPECTED_SEQ
    short = {k.split()[0]: v for k, v in S["rule_sequential"].items()}
    alone = {k.split()[0]: v for k, v in S["rule_impact"].items()}
    check("sequence: rows removed per step", short == X["sequence"], str(short))
    check("sequence: R3b alone", alone.get("R3b") == X["alone_r3b"], str(alone.get("R3b")))
    check("sequence: rows left", S["rows_after_price_rules"] == X["rows_after_price_rules"]
          and S["rows"] == X["rows"], str(S["rows_after_price_rules"]))

    # prepare_ref
    try:
        import prepare_ref
    except ImportError as e:
        check("prepare_ref: module exists", False, str(e))
        prepare_ref = None

    root = tmp / "p1root"
    raw, ref = root / "data" / "raw", root / "data" / "ref"
    raw.mkdir(parents=True); ref.mkdir(parents=True)
    src = tmp / "p1src"; syn.write_cso(src)
    doc = json.loads((src / "HPM09.json").read_text(encoding="utf-8"))
    doc["value"][1] = None                       # a missing value must survive the conversion
    (src / "HPM09.json").write_text(json.dumps(doc), encoding="utf-8")

    def zipped(rows, name):
        c = syn.write_rows(src / f"{name}.csv", rows)
        with zipfile.ZipFile(src / f"{name}.zip", "w") as z:
            z.write(c, "PPR-ALL.csv")
        return (src / f"{name}.zip").read_bytes()

    zip1, zip2 = zipped(syn.ppr_rows(), "one"), zipped(syn.contrast_rows(), "two")
    h9 = (src / "HPM09.json").read_bytes()
    served = {"PPR": zip1, "HPM09": h9, "HPQ01": h9, "HPM02": (src / "HPM02.json").read_bytes(),
              "HPA02": (src / "HPA02.json").read_bytes(), "HPM05": h9}

    def fake_fetch(url, dest, timeout=300):
        key = "PPR" if url == dl.PPR_URL else url.split("ReadDataset/")[1].split("/")[0]
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(served[key])
        return {}

    names = ("ROOT", "RAW_DIR", "REF_DIR", "MANIFEST", "fetch")
    old = {k: getattr(dl, k) for k in names}
    dl.ROOT, dl.RAW_DIR, dl.REF_DIR, dl.fetch = root, raw, ref, fake_fetch
    dl.MANIFEST = root / "data" / "manifest.json"
    load = lambda: json.loads(dl.MANIFEST.read_text(encoding="utf-8"))
    cso = lambda m: [e for e in m["files"] if e["source"].startswith("CSO")]
    try:
        dl.main([], today=TODAY)
        first = load()

        if prepare_ref:
            rc = prepare_ref.main(root=root)
            man = load()
            derived = man.get("derived", [])
            check("prepare_ref: rc 0, two derived files in manifest", rc == 0 and
                  [e["path"] for e in derived] == ["data/ref/rppi_hpm09.csv", "data/ref/cso_hpa02.csv"],
                  f"rc={rc} {[e.get('path') for e in derived]}")
            check("prepare_ref: sha256 of file and of its source", bool(derived) and all(
                e["sha256"] == hashlib.sha256((root / e["path"]).read_bytes()).hexdigest()
                and e["source_sha256"] == hashlib.sha256((root / e["source_path"]).read_bytes()).hexdigest()
                for e in derived))

            def rows(name):
                with open(ref / name, encoding="utf-8", newline="") as f:
                    return list(_csv.reader(f))

            for name, header, n in [("rppi_hpm09.csv", syn.HPM09_HEADER, syn.EXPECTED_REF["rppi_rows"]),
                                    ("cso_hpa02.csv", syn.HPA02_HEADER, syn.EXPECTED_REF["hpa02_rows"])]:
                r = rows(name)
                check(f"prepare_ref {name}: header and every cell kept", r[0] == header and len(r) - 1 == n,
                      f"{r[0]} {len(r) - 1}")
                check(f"prepare_ref {name}: sorted", r[1:] == sorted(r[1:], key=lambda x: x[:-1]))
            r = rows("rppi_hpm09.csv")
            check("prepare_ref: missing value kept as empty", sum(x[-1] == "" for x in r[1:]) == 1)
            got = [x[-1] for x in r[1:] if x[0] == "2020-01" and x[2] == "Dublin - all residential properties"
                   and x[3].startswith("Residential Property Price Index")]
            check("prepare_ref: value lands on right row", got == ["125.0"], str(got))
            before = (ref / "rppi_hpm09.csv").read_bytes()
            prepare_ref.main(root=root)
            check("prepare_ref: deterministic, LF only", (ref / "rppi_hpm09.csv").read_bytes() == before
                  and b"\r" not in before)
            check("verify-only passes with derived files", dl.main(["--verify-only"], today=TODAY) == 0)
            (ref / "cso_hpa02.csv").write_bytes(before)
            check("verify-only fails on altered derived file", dl.main(["--verify-only"], today=TODAY) == 1)
            prepare_ref.main(root=root)

        # same bytes again: the manifest describes versions of the data, not runs of the script
        old_man = load()
        old_man["generated_at_utc"] = "2000-01-01T00:00:00+00:00"
        for e in old_man["files"]:
            e["downloaded_at_utc"] = "2000-01-01T00:00:00+00:00"
        dl.MANIFEST.write_text(json.dumps(old_man, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
        kept_bytes = dl.MANIFEST.read_bytes()
        dl.main([], today=TODAY)
        check("same data downloaded again: manifest unchanged, first download date kept",
              dl.MANIFEST.read_bytes() == kept_bytes)
        by_hand = root / "by-hand.zip"
        by_hand.write_bytes(zip1)
        dl.main(["--ppr-file", str(by_hand), "--skip-cso"], today=TODAY)
        check("same zip given by hand with --skip-cso: manifest unchanged", dl.MANIFEST.read_bytes() == kept_bytes)
        by_hand.unlink()

        # --skip-cso keeps the CSO entries (and derived) of the previous manifest
        prev = load()
        first = prev
        served["PPR"] = zip2
        rc = dl.main(["--skip-cso"], today=TODAY)
        man = load()
        check("--skip-cso: rc 0, CSO entries kept unchanged", rc == 0 and len(man["files"]) == 7
              and cso(man) == cso(prev) == cso(first), f"rc={rc} files={len(man['files'])}")
        check("--skip-cso: PPR entry updated", man["files"][0]["sha256"] != prev["files"][0]["sha256"])
        check("changed data: new download date", man["files"][0]["downloaded_at_utc"][:4] != "2000"
              and man["generated_at_utc"][:4] != "2000")
        check("--skip-cso: derived entries kept", man.get("derived") == prev.get("derived"))
        rc = dl.main([], today=TODAY)
        check("full download keeps derived entries", rc == 0 and load().get("derived") == prev.get("derived"))
        doc["value"][0] = 1.0
        served["HPM09"] = json.dumps(doc).encode()
        dl.main([], today=TODAY)
        check("verify-only fails when derived files are older than their source",
              (not prepare_ref) is False and dl.main(["--verify-only"], today=TODAY) == 1)
    finally:
        for k, v in old.items():
            setattr(dl, k, v)


def chance_tests() -> None:
    """Second route of the chance estimate, with the same cases worked out by hand as test_verify.py."""
    import pandas as pd
    import profile_raw
    if not hasattr(profile_raw, "chance_estimate"):
        check("8b: chance estimate exists", False)
        return

    def frame(rows):
        return pd.DataFrame([{"sale_date": pd.Timestamp(2020, m, d), "county": "Cork", "price": float(p),
                              "addr_norm": a, "description": syn.SECOND} for m, d, p, a in rows])

    fixed = frame([(1, 1, 100000, "A"), (1, 1, 100000, "B"), (2, 1, 200000, "C"), (2, 1, 200000, "D"),
                   (2, 1, 200000, "E"), (3, 1, 100500, "F"), (3, 1, 100500, "G"), (4, 1, 300000, "H"),
                   (4, 1, 300000, "H")])
    got = profile_raw.chance_estimate(fixed, reps=2)
    observed = {"round_pairs": 1, "not_round_pairs": 1, "pairs": 2, "groups_of_3": 1, "rows_3plus": 3}
    check("8b chance: observed groups", got["observed"] == observed, str(got["observed"]))
    check("8b chance: unchanged when every price in a month is equal", got["all"] == observed, str(got["all"]))
    check("8b chance: groups of 3+ left out of the second variant",
          got["without_3plus"] == {**observed, "groups_of_3": 0, "rows_3plus": 0}, str(got["without_3plus"]))
    mixed = frame([(5, 1, 100000, "A"), (5, 1, 100000, "B"), (5, 2, 200000, "C"), (5, 2, 200000, "D")])
    got = profile_raw.chance_estimate(mixed, reps=4000)
    check("8b chance: expected number of pairs under shuffling", abs(got["all"]["pairs"] - 2 / 3) < 0.05,
          str(got["all"]))


def robustness_tests() -> None:
    """Second route of the sensitivities, same hand-worked cases as test_verify.py."""
    import pandas as pd
    import profile_raw
    if not hasattr(profile_raw, "robustness_estimate"):
        check("sensitivities exist in the second script", False)
        return
    rows = [("Cork", syn.SECOND, 2015, 100), ("Cork", syn.SECOND, 2015, 100), ("Cork", syn.NEW, 2015, 200),
            ("Cork", syn.SECOND, 2025, 150), ("Cork", syn.SECOND, 2025, 150), ("Cork", syn.NEW, 2025, 400),
            ("Cork", syn.NEW, 2025, 400), ("Cork", syn.NEW, 2025, 999999),
            ("Dublin", syn.SECOND, 2015, 100), ("Dublin", syn.NEW, 2015, 100), ("Dublin", syn.SECOND, 2025, 200),
            ("Dublin", syn.NEW, 2025, 100)]
    d = pd.DataFrame([{"county": c, "description": s, "year": y, "price": p * 1000.0, "nfmp": False,
                       "bulk_r5b": p == 999999, "bulk_r5": p == 999999} for c, s, y, p in rows])
    got = profile_raw.robustness_estimate(d, set(), [2015, 2025])
    rest, dub = got["Rest of Ireland"], got["Dublin"]
    close = lambda a, b: abs(a - b) < 1e-9
    check("sensitivities: VAT", close(rest["vat"]["R5b"]["median_change"], 2.02)
          and close(dub["vat"]["R5b"]["median_change"], 156.75 / 106.75 - 1), str(got))
    check("sensitivities: value weights", close(rest["value_weighted_change"], 0.75), str(rest))
    check("sensitivities: bulk share", rest["bulk_share"] == {"New": 25.0, "Second-hand": 0.0}, str(rest))


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="ppr_test_"))
    try:
        csv_path = syn.write_ppr_csv(tmp / "PPR-ALL.csv")
        E = syn.EXPECTED

        # --- header mapping variants
        m, _ = common.map_headers(["Date of Sale (dd/mm/yyyy)", "Address", "Postal Code", "County",
                                   "Price (\x80)", "Not Full Market Price", "VAT Exclusive",
                                   "Description of Property", "Property Size Description"])
        check("headers: Postal Code variant + mangled euro map", set(common.REQUIRED) <= set(m.values())
              and "postal_code" in m.values(), str(m))

        # --- download validators
        dl.MIN_PPR_ROWS = 100  # fixture is small; real floor stays in the script
        zpath = tmp / "PPR-ALL.zip"
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(csv_path, "PPR-ALL.csv")
        outdir = tmp / "extract"; outdir.mkdir()
        ok = dl.validate_ppr_zip(zpath, outdir, TODAY)
        check("zip: valid fixture passes", ok["rows"] == E["rows"] and ok["encoding"] == "cp1252",
              f"rows={ok['rows']} enc={ok['encoding']}")

        trunc = tmp / "trunc.zip"; trunc.write_bytes(zpath.read_bytes()[: zpath.stat().st_size // 2])
        expect_fail("zip: truncated zip fails", lambda: dl.validate_ppr_zip(trunc, outdir, TODAY))
        empty = tmp / "empty.zip"; empty.write_bytes(b"")
        expect_fail("zip: empty file fails", lambda: dl.validate_ppr_zip(empty, outdir, TODAY))
        html = tmp / "html.zip"; html.write_bytes(b"<!DOCTYPE html><html>disclaimer</html>")
        expect_fail("zip: HTML page fails", lambda: dl.validate_ppr_zip(html, outdir, TODAY))
        expect_fail("zip: missing file fails", lambda: dl.validate_ppr_zip(tmp / "nope.zip", outdir, TODAY))

        cut = tmp / "cut.csv"
        raw = csv_path.read_bytes()
        cut.write_bytes(raw[: raw.rfind(b'","')])  # last row loses fields and terminator
        expect_fail("csv: truncated last row fails", lambda: dl.validate_ppr_csv(cut, TODAY))
        expect_fail("csv: stale file fails", lambda: dl.validate_ppr_csv(csv_path, dt.date(2030, 1, 1)))

        ref = tmp / "ref"; syn.write_cso(ref)
        js = dl.validate_jsonstat(ref / "HPM09.json")
        check("jsonstat: valid passes, last period 202512",
              js["last_period"]["code"] == "202512", str(js["last_period"]))
        bad = json.loads((ref / "HPM09.json").read_text()); bad["value"] = bad["value"][:-1]
        (tmp / "bad.json").write_text(json.dumps(bad))
        expect_fail("jsonstat: wrong value length fails", lambda: dl.validate_jsonstat(tmp / "bad.json"))
        (tmp / "cut.json").write_text((ref / "HPM09.json").read_text()[:500])
        expect_fail("jsonstat: truncated JSON fails", lambda: dl.validate_jsonstat(tmp / "cut.json"))

        # --- jsonstat parser: row-major order
        doc = common.load_jsonstat(ref / "HPM09.json")
        df = common.jsonstat_to_df(doc)
        r = df[(df["Month_code"] == "202001") & (df["Type of Residential Property"] == "Dublin - all residential properties")
               & (df["Statistic"].str.startswith("Residential Property Price Index"))]
        check("jsonstat_to_df: value lands on right cell", len(r) == 1 and r["value"].iloc[0] == 125.0,
              str(r["value"].tolist()))

        # --- profiler
        import profile_raw
        md, S = profile_raw.profile(csv_path, TODAY)
        d = S["duplicates"]
        for name, got, exp in [
            ("rows", S["rows"], E["rows"]), ("encoding", S["encoding"], E["encoding"]),
            ("bad dates", S["bad_dates"], E["bad_dates"]), ("bad prices", S["bad_prices"], E["bad_prices"]),
            ("exact excess", d["exact_excess_rows"], E["exact_excess"]),
            ("exact rows in groups", d["exact_rows_in_groups"], E["exact_rows_in_groups"]),
            ("near-dup A excess", d["nd1_excess_rows"], E["nd1_excess"]),
            ("bulk groups", S["bulk"]["groups"], E["bulk_groups"]), ("bulk rows", S["bulk"]["rows"], E["bulk_rows"]),
            ("price < 1,000", S["extremes"]["lt"]["1000"], E["lt_1000"]),
            ("price > 10M", S["extremes"]["gt"]["10000000"], E["gt_10m"]),
            ("NFMP = Yes", S["rule_impact"]["R4 Not Full Market Price = Yes"], E["nfmp_yes"]),
        ]:
            check(f"profile: {name}", got == exp, f"expected {exp}, got {got}")
        check("profile: Irish description flagged", "'Teach/Árasán Cónaithe Atháimhe' | " in md
              and "| True | True |" in md.split("Teach/Árasán Cónaithe Atháimhe")[1][:40], "")
        check("profile: no address text in output", "Main Street" not in md and "Oak Drive" not in md, "")

        # --- contrast end-to-end on synthetic CSO
        import contrast_official as co
        co.PPR_CSV_DEFAULT = csv_path
        co.REF_DIR = ref
        co.DOCS_DIR = tmp
        rc = co.main()
        txt = (tmp / "contrast.md").read_text(encoding="utf-8") if rc == 0 else ""
        check("contrast: runs and writes contrast.md", rc == 0 and "## C." in txt, f"rc={rc}")

        new_tests(tmp)
        fix_tests(tmp)
        phase1_tests(tmp)
        chance_tests()
        robustness_tests()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    width = max(len(n) for n, _, _ in results)
    for n, ok, det in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {n:<{width}}  {det[:110]}")
    failed = sum(not ok for _, ok, _ in results)
    print(f"\n{len(results) - failed}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

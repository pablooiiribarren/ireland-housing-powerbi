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

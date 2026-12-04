#!/usr/bin/env python3
"""Tests of the copy of the register without addresses (the Release asset). Synthetic data only.

The copy has to give exactly the same results as the original file and must not hold any address
or Eircode. Run: python script/tests/test_release.py
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import synthetic as syn  # noqa: E402
import test_verify as tv  # noqa: E402
import verify  # noqa: E402

try:
    import make_release_data as mr
except ImportError:
    mr = None

results: list[tuple[str, bool, str]] = []
HEADER = ["Date of Sale (dd/mm/yyyy)", "County", "Price (€)", "Not Full Market Price", "VAT Exclusive",
          "Description of Property", "Property Size Description", "Address SHA-256", "Address key SHA-256"]


def check(name: str, cond, detail="") -> None:
    results.append((name, bool(cond), str(detail)))


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def rows() -> list[list[str]]:
    """The register of test_verify plus: two rows that differ only in the Eircode (R3b, not R3),
    an accented address with commas, and the same address written two ways."""
    out = tv.register()
    a = syn._row("07/03/2016", "Apt 9, Teach Árasán, Main St.", "Dublin", 333_000)
    b = list(a)
    b[3] = "A94X1Y2"
    c = list(a)
    c[1] = "APT 9 TEACH ÁRASÁN MAIN ST"
    c[4] = syn.euro(444_000)
    return out + [a, b, c]


def main() -> int:
    if mr is None:
        check("make_release_data exists", False)
        return report()
    tmp = Path(tempfile.mkdtemp(prefix="release_test_"))
    try:
        run(tmp)
    except Exception as e:  # noqa: BLE001
        check("tests run to the end", False, f"{type(e).__name__}: {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return report()


def run(tmp: Path) -> None:
    original = rows()
    raw = tmp / "data" / "raw"
    raw.mkdir(parents=True)
    syn.write_rows(raw / "PPR-ALL.csv", original)

    # ---- content of the copy
    data = mr.derive(raw / "PPR-ALL.csv")
    table = list(csv.reader(io.StringIO(data.decode("utf-8"))))
    check("copy: header", table[0] == HEADER, table[0])
    check("copy: one row per register row, same order",
          [r[0] for r in table[1:]] == [r[0] for r in original] and len(table) - 1 == len(original))
    check("copy: other columns unchanged",
          [r[1:7] for r in table[1:]] == [[r[2], r[4], r[5], r[6], r[7], r[8]] for r in original])
    text = data.decode("utf-8").upper()
    leaked = [x for r in original for x in (r[1], r[3]) if x and x.upper() in text]
    check("copy: no address and no Eircode", not leaked and "ROAD" not in text and "TEACH ÁRASÁN" not in text,
          leaked[:3])
    last3 = table[-3:]
    a = original[-3]
    check("copy: first hash is address and Eircode as they are", last3[0][7] == sha(a[1] + "\x1f")
          and last3[1][7] == sha(a[1] + "\x1fA94X1Y2") and last3[0][7] != last3[1][7], last3[0][7])
    check("copy: second hash is the normalised address", last3[0][8] == sha("APT 9 TEACH ÁRASÁN MAIN ST")
          and last3[0][8] == last3[2][8], last3[0][8])

    # ---- same results from either file
    block = mr.build(tmp)
    copy_csv = tmp / "data" / "derived" / "PPR-ALL-no-addresses.csv"
    copy_zip = tmp / "data" / "derived" / "PPR-ALL-no-addresses.zip"
    check("build: csv and zip written and recorded",
          [(f["path"], f["sha256"]) for f in block["files"]]
          == [(p.relative_to(tmp).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest())
              for p in (copy_csv, copy_zip)], block)
    check("build: records which register it came from", block["rows"] == len(original) and block["source_sha256"]
          == hashlib.sha256((raw / "PPR-ALL.csv").read_bytes()).hexdigest(), block)
    first = copy_zip.read_bytes()
    mr.build(tmp)
    check("build: the same input gives the same zip", copy_zip.read_bytes() == first)
    with zipfile.ZipFile(copy_zip) as z:
        check("zip: holds the csv only", z.namelist() == ["PPR-ALL-no-addresses.csv"]
              and z.read(z.namelist()[0]) == copy_csv.read_bytes(), z.namelist())
    from_original = verify.build_sales(verify.read_register(raw / "PPR-ALL.csv"))
    from_copy = verify.build_sales(verify.read_register(copy_csv))
    check("verify: same rows removed by R3 and R3b", from_original[1] == from_copy[1],
          (from_original[1], from_copy[1]))
    check("verify: the Eircode pair is R3b, not R3", from_original[1]["removed_R3"] == 1
          and from_original[1]["removed_R3b"] == 2, from_original[1])
    results_of = [verify.compute(verify.read_register(p), tv.rppi_doc(), years=[2015, 2016], min_n=2)
                  for p in (raw / "PPR-ALL.csv", copy_csv)]
    check("verify: identical results from the register and from the copy",
          json.dumps(results_of[0], sort_keys=True) == json.dumps(results_of[1], sort_keys=True))

    import common
    cols = ["date_raw", "address", "eircode", "county", "price_raw", "nfmp_raw", "vat_excl_raw",
            "description", "size_desc"]
    frames = [common.load_ppr(p)[0] for p in (raw / "PPR-ALL.csv", copy_csv)]
    kept = [list(f[~f.duplicated(subset=cols)]["row_id"]) for f in frames]
    check("pandas loader: same exact duplicates in both", kept[0] == kept[1] and len(kept[0]) == len(original) - 1,
          [len(k) for k in kept])

    expected_files(tmp, block, copy_csv)
    registration(tmp, block, copy_zip)


def expected_files(tmp: Path, block: dict, copy_csv: Path) -> None:
    """verify.py expected writes the same bytes from the register and from the copy."""
    raw_csv = tmp / "data" / "raw" / "PPR-ALL.csv"
    entry = {"licence": "L (u)", "downloaded_at_utc": "2026-12-04T00:00:00+00:00"}
    manifest = {"files": [
        {"source": "PPR", "path": "data/raw/PPR-ALL.zip", "sha256": "z", "checks": {"rows": 1}, **entry},
        {"source": "PPR", "path": "data/raw/PPR-ALL.csv",
         "sha256": hashlib.sha256(raw_csv.read_bytes()).hexdigest(), **entry},
        {"source": "CSO HPM09", "path": "data/ref/HPM09.json", **entry},
        {"source": "CSO HPA02", "path": "data/ref/HPA02.json", **entry}], "release_copy": block}
    (tmp / "data" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (tmp / "data" / "ref").mkdir()
    (tmp / "data" / "ref" / "HPM09.json").write_text(json.dumps(tv.rppi_doc()), encoding="utf-8")
    (tmp / "docs").mkdir()
    names = ("ROOT", "PPR_CSV", "PPR_COPY", "HPM09", "MANIFEST", "EXPECTED")
    saved = {n: getattr(verify, n) for n in names}
    try:
        verify.ROOT, verify.PPR_CSV, verify.PPR_COPY = tmp, raw_csv, copy_csv
        verify.HPM09, verify.MANIFEST = tmp / "data" / "ref" / "HPM09.json", tmp / "data" / "manifest.json"
        verify.EXPECTED = tmp / "docs" / "expected_metrics.json"
        outputs = {}
        for source in ("register", "copy"):
            rc = verify.write_expected(source)
            outputs[source] = verify.EXPECTED.read_bytes() if rc == 0 else None
        check("expected: byte-identical from the register and from the copy",
              outputs["register"] is not None and outputs["register"] == outputs["copy"])
        hidden = raw_csv.with_suffix(".hidden")
        raw_csv.rename(hidden)
        check("expected: with no register file the copy is used", verify.write_expected() == 0
              and verify.EXPECTED.read_bytes() == outputs["copy"])
        good = copy_csv.read_bytes()
        copy_csv.write_bytes(good + good.splitlines(keepends=True)[-1])
        check("expected: a copy that is not the recorded one is refused", verify.write_expected() != 0)
        copy_csv.write_bytes(good)
        hidden.rename(raw_csv)
    finally:
        for n, v in saved.items():
            setattr(verify, n, v)


def registration(tmp: Path, block: dict, copy_zip: Path) -> None:
    """download_data.py --release-copy, as in a clean clone."""
    import download_data as dl
    clone = tmp / "clone"
    (clone / "data").mkdir(parents=True)
    manifest = clone / "data" / "manifest.json"
    manifest.write_text(json.dumps({"files": [], "release_copy": block}), encoding="utf-8")
    before = manifest.read_bytes()
    names = ("ROOT", "RAW_DIR", "REF_DIR", "MANIFEST", "fetch")
    saved = {n: getattr(dl, n) for n in names}
    try:
        dl.ROOT, dl.RAW_DIR, dl.REF_DIR, dl.MANIFEST = clone, clone / "data" / "raw", clone / "data" / "ref", manifest

        def no_network(*_a, **_k):
            raise AssertionError("no download expected")

        dl.fetch = no_network
        target = clone / "data" / "derived" / "PPR-ALL-no-addresses.csv"
        bad = tmp / "bad.zip"
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("PPR-ALL-no-addresses.csv", "x\n")
        check("clone: another zip is refused", dl.main(["--release-copy", str(bad)]) != 0 and not target.exists())
        rc = dl.main(["--release-copy", str(copy_zip)])
        check("clone: the recorded zip is extracted", rc == 0 and target.exists()
              and hashlib.sha256(target.read_bytes()).hexdigest() == block["files"][0]["sha256"], rc)
        check("clone: the manifest is not touched", manifest.read_bytes() == before)
    finally:
        for n, v in saved.items():
            setattr(dl, n, v)


def report() -> int:
    for n, ok, det in results:
        if not ok:
            print(f"[FAIL] {n}  {det[:200]}")
    failed = sum(not ok for _, ok, _ in results)
    print(f"{len(results) - failed}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

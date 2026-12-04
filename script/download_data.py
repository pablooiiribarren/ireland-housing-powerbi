#!/usr/bin/env python3
"""Download the project's official sources and write data/manifest.json.

Sources
  PPR  Residential Property Price Register (PSRA), full file PPR-ALL.zip
       -> data/raw/PPR-ALL.zip and the extracted CSV in data/raw/
  CSO  PxStat tables as JSON-stat 2.0 -> data/ref/<TABLE>.json
       HPM09  RPPI monthly, national / Dublin / regions, houses / apartments
       HPQ01  RPPI quarterly, new vs existing
       HPM02  Transactions by county: volume, value, mean, median;
              filings vs executions; buyer type; market vs non-market
       HPA02  Same as HPM02 but annual (true annual medians)
       HPM05  Household market purchases by RPPI region (incl. Dublin LAs),
              house vs apartment, new vs existing

Every file is downloaded into a staging folder and checked there. Only if all
of them pass do they replace the previous files and data/manifest.json. If any
is missing, empty, truncated or structurally invalid, nothing is replaced, the
errors go to data/manifest.failed.json and the script exits with status 1.
The manifest records URL, size, sha256, UTC download time and the checks run.
A file whose bytes have not changed keeps its previous entry (and download
time), so running the script again on the same data leaves the manifest as it is.

Usage
  python script/download_data.py                 # download everything
  python script/download_data.py --ppr-file X    # register a PPR-ALL.zip downloaded by hand
  python script/download_data.py --skip-cso      # PPR only; keeps the CSO entries of the manifest
  python script/download_data.py --verify-only   # re-hash local files against the manifest
Only the Python standard library is used.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_release_data  # noqa: E402
from common import (MANIFEST, RAW_DIR, REF_DIR, REQUIRED, ROOT,  # noqa: E402
                    detect_encoding, map_headers)

PPR_URL = ("https://www.propertypriceregister.ie/website/npsra/ppr/npsra-ppr.nsf/"
           "Downloads/PPR-ALL.zip/$FILE/PPR-ALL.zip")
CSO_URL = ("https://ws.cso.ie/public/api.restful/"
           "PxStat.Data.Cube_API.ReadDataset/{table}/JSON-stat/2.0/en")
CSO_TABLES = ["HPM09", "HPQ01", "HPM02", "HPA02", "HPM05"]

LICENCES = {
    "PPR": ("PSRA re-use terms (https://www.psr.ie/re-use-of-public-sector-information/): "
            "free re-use, acknowledge source and PSRA copyright, reproduce accurately, "
            "not misleading, not mainly for advertising, not for illegal, immoral, "
            "fraudulent or dishonest purposes. No named open licence on the "
            "PSRA site; data.gov.ie lists the PSRA Dublin subset as CC BY."),
    "CSO": ("CC BY 4.0 (https://www.cso.ie/en/aboutus/whoweare/copyrightpolicy/). "
            "Copyright Government of Ireland / CSO; acknowledge the source."),
}

# Conservative sanity floors. They catch empty or badly truncated files; they
# are deliberately far below the expected size and are not data claims.
MIN_PPR_ROWS = 300_000
MIN_PPR_FIRST_YEAR = 2010
MAX_STALENESS_DAYS = 120  # newest Date of Sale must be within this of today

USER_AGENT = "ireland-housing-powerbi/0.1 (portfolio project; python urllib)"


class CheckError(Exception):
    pass


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str, dest: Path, timeout: int = 300) -> dict:
    """Stream url to dest via a temp file. Fails on short reads."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if resp.status != 200:
            raise CheckError(f"{url}: HTTP {resp.status}")
        headers = {k.lower(): v for k, v in resp.headers.items()}
        expected = int(headers["content-length"]) if "content-length" in headers else None
        with tempfile.NamedTemporaryFile(delete=False, dir=dest.parent) as tmp:
            n = 0
            for chunk in iter(lambda: resp.read(1 << 20), b""):
                tmp.write(chunk)
                n += len(chunk)
    if n == 0:
        Path(tmp.name).unlink(missing_ok=True)
        raise CheckError(f"{url}: empty response")
    if expected is not None and n != expected:
        Path(tmp.name).unlink(missing_ok=True)
        raise CheckError(f"{url}: truncated ({n} bytes received, Content-Length {expected})")
    shutil.move(tmp.name, dest)
    return {
        "http_content_type": headers.get("content-type"),
        "http_content_length": expected,
        "http_last_modified": headers.get("last-modified"),
        "http_etag": headers.get("etag"),
    }


# --------------------------------------------------------------------------
# Validators (pure functions on local files; covered by script/tests)
# --------------------------------------------------------------------------

def validate_ppr_zip(zip_path: Path, out_dir: Path, today: dt.date) -> dict:
    if not zip_path.exists():
        raise CheckError(f"missing: {zip_path}")
    if zip_path.stat().st_size == 0:
        raise CheckError(f"empty: {zip_path}")
    head = zip_path.read_bytes()[:512].lower()
    if b"<html" in head or b"<!doctype" in head:
        raise CheckError(f"{zip_path} is an HTML page, not a zip (disclaimer page?). "
                         "Download PPR-ALL.zip by hand and use --ppr-file.")
    if not zipfile.is_zipfile(zip_path):
        raise CheckError(f"{zip_path} is not a valid zip (truncated?)")
    with zipfile.ZipFile(zip_path) as z:
        bad = z.testzip()
        if bad is not None:
            raise CheckError(f"{zip_path}: CRC error in member {bad}")
        csvs = [m for m in z.namelist() if m.lower().endswith(".csv")]
        if len(csvs) != 1:
            raise CheckError(f"{zip_path}: expected exactly one CSV, found {z.namelist()}")
        member = csvs[0]
        target = out_dir / Path(member).name
        with z.open(member) as src, open(target, "wb") as dst:
            shutil.copyfileobj(src, dst)
    checks = validate_ppr_csv(target, today)
    checks["zip_member"] = member
    checks["extracted_csv"] = (target.relative_to(ROOT) if target.is_relative_to(ROOT) else target).as_posix()
    return checks


def validate_ppr_csv(csv_path: Path, today: dt.date) -> dict:
    raw = csv_path.read_bytes()
    if not raw:
        raise CheckError(f"empty: {csv_path}")
    enc = detect_encoding(raw)
    text = raw.decode(enc.encoding)
    reader = csv.reader(io.StringIO(text))
    try:
        header = next(reader)
    except StopIteration:
        raise CheckError(f"{csv_path}: no header")
    mapping, unmapped = map_headers(header)
    missing = [c for c in REQUIRED if c not in mapping.values()]
    if missing:
        raise CheckError(f"{csv_path}: missing columns {missing}; header={header}")
    date_idx = [i for i, h in enumerate(header) if mapping.get(h) == "date_raw"][0]
    n_rows, bad_rows, years = 0, [], {}
    min_d, max_d = None, None
    for n_rows, row in enumerate(reader, start=1):
        if len(row) != len(header):
            bad_rows.append(n_rows)
            continue
        try:
            d = dt.datetime.strptime(row[date_idx].strip(), "%d/%m/%Y").date()
        except ValueError:
            continue
        years[d.year] = years.get(d.year, 0) + 1
        min_d = d if min_d is None or d < min_d else min_d
        max_d = d if max_d is None or d > max_d else max_d
    if bad_rows:
        raise CheckError(f"{csv_path}: {len(bad_rows)} rows with wrong field count "
                         f"(first: {bad_rows[:5]}); file truncated or malformed")
    if not text.endswith(("\n", "\r")):
        raise CheckError(f"{csv_path}: last line has no line terminator (truncated?)")
    if n_rows < MIN_PPR_ROWS:
        raise CheckError(f"{csv_path}: only {n_rows} data rows (< {MIN_PPR_ROWS})")
    if min_d is None or min_d.year > MIN_PPR_FIRST_YEAR:
        raise CheckError(f"{csv_path}: earliest sale {min_d}, expected {MIN_PPR_FIRST_YEAR}")
    # Ignore implausible future dates when checking freshness; they are profiled later.
    plausible_max = max((y for y in years if y <= today.year), default=None)
    if plausible_max is None or (today.year - plausible_max) > 1:
        raise CheckError(f"{csv_path}: newest plausible sale year {plausible_max} looks stale")
    expected_years = set(range(MIN_PPR_FIRST_YEAR, plausible_max + 1))
    missing_years = sorted(expected_years - set(years))
    if missing_years:
        raise CheckError(f"{csv_path}: no rows for years {missing_years}")
    return {
        "encoding": enc.encoding,
        "rows": n_rows,
        "header": header,
        "unmapped_headers": unmapped,
        "min_sale_date": str(min_d),
        "max_sale_date": str(max_d),
        "rows_by_year": dict(sorted(years.items())),
    }


def validate_jsonstat(path: Path) -> dict:
    if not path.exists():
        raise CheckError(f"missing: {path}")
    if path.stat().st_size == 0:
        raise CheckError(f"empty: {path}")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise CheckError(f"{path}: invalid JSON (truncated?) {e}")
    if doc.get("class") != "dataset" or "id" not in doc or "size" not in doc:
        raise CheckError(f"{path}: not a JSON-stat 2.0 dataset")
    n = 1
    for s in doc["size"]:
        n *= s
    values = doc.get("value")
    n_values = len(values) if isinstance(values, list) else None
    if isinstance(values, list) and n_values != n:
        raise CheckError(f"{path}: {n_values} values but dimensions imply {n}")
    non_null = (sum(v is not None for v in values) if isinstance(values, list)
                else len(values or {}))
    if non_null == 0:
        raise CheckError(f"{path}: no non-null observations")
    time_dims = doc.get("role", {}).get("time", [])
    last_period = None
    if time_dims:
        cat = doc["dimension"][time_dims[0]]["category"]
        idx = cat["index"]
        codes = idx if isinstance(idx, list) else sorted(idx, key=idx.get)
        last_period = {"code": codes[-1], "label": cat.get("label", {}).get(codes[-1])}
    return {
        "label": doc.get("label"),
        "updated": doc.get("updated"),
        "dimensions": dict(zip(doc["id"], doc["size"])),
        "cells": n,
        "non_null": non_null,
        "last_period": last_period,
    }


# --------------------------------------------------------------------------

def entry(source: str, url: str | None, path: Path, checks: dict, http: dict | None,
          final: Path | None = None) -> dict:
    """Describe the file at `path`; `final` is where it will live if it is still staged."""
    return {
        "source": source,
        "url": url,
        "path": (final or path).relative_to(ROOT).as_posix(),
        "bytes": path.stat().st_size,
        "sha256": sha256_of(path),
        "downloaded_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "licence": LICENCES["PPR" if source == "PPR" else "CSO"],
        "http": http,
        "checks": checks,
    }


def verify_only() -> int:
    if not MANIFEST.exists():
        print(f"[FAIL] no manifest at {MANIFEST}")
        return 1
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    ok = True
    sources = {e["path"]: e["sha256"] for e in man["files"]}
    release = man.get("release_copy", {}).get("files", [])
    has_copy = any((ROOT / e["path"]).exists() for e in release)
    for e in man["files"] + man.get("derived", []) + release:
        p = ROOT / e["path"]
        if not p.exists():
            # a clone built from the copy without addresses has no register file, and may lack the zip
            if has_copy and (e.get("source") == "PPR" or e["path"].endswith(".zip")):
                print(f"[SKIP] {e['path']} (not needed with the copy without addresses)"); continue
            print(f"[FAIL] missing {e['path']}"); ok = False; continue
        if p.stat().st_size != e["bytes"] or sha256_of(p) != e["sha256"]:
            print(f"[FAIL] {e['path']} differs from manifest"); ok = False; continue
        if "source_path" in e and sources.get(e["source_path"]) != e["source_sha256"]:
            print(f"[FAIL] {e['path']} was made from another version of {e['source_path']}; "
                  "run script/prepare_ref.py"); ok = False; continue
        print(f"[OK]   {e['path']}")
    return 0 if ok else 1


def previous_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}


def register_copy(zip_path: Path) -> int:
    """Extract the Release asset, only if it is the one data/manifest.json records. Nothing else changes."""
    block = previous_manifest().get("release_copy")
    if not block:
        print("[FAIL] data/manifest.json records no copy without addresses")
        return 1
    recorded_csv, recorded_zip = block["files"]
    if not zip_path.exists() or sha256_of(zip_path) != recorded_zip["sha256"]:
        print(f"[FAIL] {zip_path} is missing or is not the zip recorded in data/manifest.json "
              f"(sha256 {recorded_zip['sha256']})")
        return 1
    with zipfile.ZipFile(zip_path) as z:
        data = z.read(Path(recorded_csv["path"]).name)
    if hashlib.sha256(data).hexdigest() != recorded_csv["sha256"]:
        print("[FAIL] the CSV inside the zip does not match data/manifest.json")
        return 1
    target = ROOT / recorded_csv["path"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    print(f"[OK]   {recorded_csv['path']}: {block['rows']:,} rows, as recorded in data/manifest.json")
    return 0


def main(argv: list[str] | None = None, today: dt.date | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ppr-file", type=Path, help="use a PPR-ALL.zip downloaded by hand")
    ap.add_argument("--release-copy", type=Path,
                    help="use PPR-ALL-no-addresses.zip from the Release (exact published figures)")
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--skip-cso", action="store_true")
    args = ap.parse_args(argv)
    if args.verify_only:
        return verify_only()
    if args.release_copy:
        return register_copy(args.release_copy)

    today = today or dt.date.today()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REF_DIR.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".staging-", dir=RAW_DIR))
    try:
        return download_all(args, today, staging)
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def download_all(args: argparse.Namespace, today: dt.date, staging: Path) -> int:
    files, errors = [], []
    pending: list[tuple[Path, Path]] = []  # (staged, final)

    # PPR
    zip_path, final_zip = staging / "PPR-ALL.zip", RAW_DIR / "PPR-ALL.zip"
    try:
        if args.ppr_file:
            shutil.copyfile(args.ppr_file, zip_path)
            http, url = None, f"manual download of {PPR_URL}"
        else:
            print(f"Downloading PPR -> {final_zip}")
            http, url = fetch(PPR_URL, zip_path), PPR_URL
        checks = validate_ppr_zip(zip_path, staging, today)
        csv_path = staging / Path(checks["zip_member"]).name
        final_csv = RAW_DIR / csv_path.name
        checks["extracted_csv"] = final_csv.relative_to(ROOT).as_posix()
        files.append(entry("PPR", url, zip_path, checks, http, final_zip))
        files.append(entry("PPR", None, csv_path, {"extracted_from": final_zip.name}, None, final_csv))
        pending += [(zip_path, final_zip), (csv_path, final_csv)]
        print(f"[OK]   PPR: {checks['rows']:,} rows, {checks['min_sale_date']} .. "
              f"{checks['max_sale_date']}, encoding {checks['encoding']}")
    except Exception as e:  # noqa: BLE001 - report every failure, then exit 1
        errors.append(f"PPR: {e}")
        print(f"[FAIL] PPR: {e}")

    # CSO
    previous = previous_manifest()
    if args.skip_cso:
        kept = [e for e in previous.get("files", []) if e["source"].startswith("CSO")]
        files += kept
        print(f"CSO skipped: {len(kept)} entries kept from the previous manifest")
    else:
        for t in CSO_TABLES:
            p, final = staging / f"{t}.json", REF_DIR / f"{t}.json"
            url = CSO_URL.format(table=t)
            try:
                print(f"Downloading CSO {t} -> {final}")
                http = fetch(url, p)
                checks = validate_jsonstat(p)
                files.append(entry(f"CSO {t}", url, p, checks, http, final))
                pending.append((p, final))
                lp = checks["last_period"]
                print(f"[OK]   {t}: {checks['non_null']:,} values, last period "
                      f"{lp['label'] if lp else '?'}, updated {checks['updated']}")
            except Exception as e:  # noqa: BLE001
                errors.append(f"CSO {t}: {e}")
                print(f"[FAIL] CSO {t}: {e}")

    before = {e["path"]: e for e in previous.get("files", [])}
    files = [before[e["path"]] if before.get(e["path"], {}).get("sha256") == e["sha256"] else e for e in files]
    unchanged = not errors and files == previous.get("files")
    manifest = {
        "generated_at_utc": (previous["generated_at_utc"] if unchanged
                             else dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")),
        "script": "script/download_data.py",
        "files": files,
        "errors": errors,
    }
    for key in previous:  # written by prepare_ref.py and make_release_data.py; verify-only detects stale ones
        if key in ("derived", "release_copy"):
            manifest[key] = previous[key]
    failed = MANIFEST.with_name("manifest.failed.json")
    if errors:
        manifest["note"] = "Nothing was replaced: the files listed here were checked and then discarded."
        failed.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
        print(f"{len(errors)} source(s) failed; see above. Previous files and manifest kept; "
              f"details in {failed.relative_to(ROOT)}")
        return 1
    for staged, final in pending:
        os.replace(staged, final)
    if pending and (ROOT / "data" / "raw" / "PPR-ALL.csv").exists():
        manifest["release_copy"] = make_release_data.build(ROOT)
        if unchanged and manifest["release_copy"] != previous.get("release_copy"):
            manifest["generated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    failed.unlink(missing_ok=True)
    print(f"Manifest -> {MANIFEST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

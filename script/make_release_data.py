#!/usr/bin/env python3
"""Make the copy of the register that holds no address and no Eircode.

  data/raw/PPR-ALL.csv -> data/derived/PPR-ALL-no-addresses.csv and .zip (the Release asset),
  recorded under "release_copy" in data/manifest.json. download_data.py runs it after a download;
  the model and verify.py can both work from the copy.

Columns kept as they are: date, county, price, Not Full Market Price, VAT Exclusive, description,
size. The address and the Eircode are replaced by two SHA-256 hashes:
  - "Address SHA-256": the address and the Eircode exactly as written (rule R3 compares every
    column, and some rows differ only in the Eircode);
  - "Address key SHA-256": the normalised address (rules R3b, R5b and R5).
Rows keep their order. This reduces the personal data passed on; it does not anonymise it: the
register is public, so a row can be matched back to it.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, normalise_address  # noqa: E402

NAME = "PPR-ALL-no-addresses"
SOURCE_PREFIXES = ("Date of Sale", "Address", "County", "Eircode", "Price", "Not Full Market Price",
                   "VAT Exclusive", "Description of Property", "Property Size Description")
HEADER = ["Date of Sale (dd/mm/yyyy)", "County", "Price (€)", "Not Full Market Price", "VAT Exclusive",
          "Description of Property", "Property Size Description", "Address SHA-256", "Address key SHA-256"]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def derive(source_csv: Path) -> bytes:
    """The copy, as UTF-8 CSV bytes."""
    with open(source_csv, encoding="cp1252", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        if len(header) != 9 or not all(h.startswith(p) for h, p in zip(header, SOURCE_PREFIXES)):
            raise ValueError(f"unexpected header: {header}")
        rows = list(reader)
    keys = normalise_address(pd.Series([r[1] for r in rows], dtype=str)).tolist()
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\r\n")
    writer.writerow(HEADER)
    for row, key in zip(rows, keys):
        date, address, county, eircode, price, nfmp, vat, description, size = row
        writer.writerow([date, county, price, nfmp, vat, description, size,
                         _sha(f"{address}\x1f{eircode}".encode("utf-8")), _sha(key.encode("utf-8"))])
    return out.getvalue().encode("utf-8")


def build(root: Path = ROOT) -> dict:
    """Write the csv and the zip; return what the manifest records about them."""
    source = root / "data" / "raw" / "PPR-ALL.csv"
    folder = root / "data" / "derived"
    folder.mkdir(parents=True, exist_ok=True)
    data = derive(source)
    csv_path, zip_path = folder / f"{NAME}.csv", folder / f"{NAME}.zip"
    csv_path.write_bytes(data)
    member = zipfile.ZipInfo(f"{NAME}.csv", date_time=(1980, 1, 1, 0, 0, 0))  # fixed: same input, same zip
    member.compress_type, member.create_system = zipfile.ZIP_DEFLATED, 0
    with zipfile.ZipFile(zip_path, "w") as z:
        z.writestr(member, data, compresslevel=9)
    return {
        "script": "script/make_release_data.py",
        "source_path": "data/raw/PPR-ALL.csv",
        "source_sha256": _sha(source.read_bytes()),
        "rows": data.count(b"\r\n") - 1,
        "files": [{"path": p.relative_to(root).as_posix(), "bytes": p.stat().st_size, "sha256": _sha(p.read_bytes())}
                  for p in (csv_path, zip_path)],
    }


def main(root: Path = ROOT) -> int:
    manifest_path = root / "data" / "manifest.json"
    if not manifest_path.exists():
        print(f"[FAIL] {manifest_path} not found. Run script/download_data.py first.")
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    recorded = {e["path"]: e["sha256"] for e in manifest["files"]}
    source = root / "data" / "raw" / "PPR-ALL.csv"
    if not source.exists() or _sha(source.read_bytes()) != recorded.get("data/raw/PPR-ALL.csv"):
        print("[FAIL] data/raw/PPR-ALL.csv is missing or does not match data/manifest.json")
        return 1
    manifest["release_copy"] = build(root)
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    for e in manifest["release_copy"]["files"]:
        print(f"[OK]   {e['path']}: {e['bytes']:,} bytes, sha256 {e['sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

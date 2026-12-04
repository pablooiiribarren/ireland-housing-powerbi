#!/usr/bin/env python3
"""Convert the CSO JSON-stat tables used by the model into sorted CSV files.

  data/ref/HPM09.json -> data/ref/rppi_hpm09.csv   (RPPI, monthly)
  data/ref/HPA02.json -> data/ref/cso_hpa02.csv    (transactions, annual)

Nothing is filtered or cleaned: one row per cell of the cube, missing values as
empty fields. Rows are sorted by all the key columns; UTF-8, LF line endings.
The sha256 of each CSV and of its source go to the "derived" list of
data/manifest.json.

Usage: python script/prepare_ref.py
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, jsonstat_to_df, load_jsonstat  # noqa: E402

# output name -> (source table, [(output column, column of the flattened cube)])
OUTPUTS = {
    "rppi_hpm09.csv": ("HPM09", [("month", "Month_code"),
                                 ("series_code", "Type of Residential Property_code"),
                                 ("series", "Type of Residential Property"),
                                 ("statistic", "Statistic")]),
    "cso_hpa02.csv": ("HPA02", [("year", "Year"), ("county", "County"),
                                ("dwelling_status", "Dwelling Status"),
                                ("stamp_duty_event", "Stamp Duty Event"),
                                ("buyer_type", "Type of Buyer"), ("sale_type", "Type of Sale"),
                                ("statistic", "Statistic")]),
}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def convert(source: Path, columns: list[tuple[str, str]]) -> bytes:
    df = jsonstat_to_df(load_jsonstat(source))
    keys = []
    for name, col in columns:
        s = df[col].astype(str)
        if name == "month":  # 201501 -> 2015-01
            s = s.str[:4] + "-" + s.str[4:]
        keys.append(s.tolist())
    values = ["" if pd.isna(v) else repr(float(v)) for v in df["value"].tolist()]
    rows = sorted(zip(*keys, values), key=lambda r: r[:-1])
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow([name for name, _ in columns] + ["value"])
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


def main(root: Path = ROOT) -> int:
    ref = root / "data" / "ref"
    manifest_path = root / "data" / "manifest.json"
    if not manifest_path.exists():
        print(f"[FAIL] {manifest_path} not found. Run script/download_data.py first.")
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    recorded = {e["path"]: e["sha256"] for e in manifest["files"]}
    outputs, derived = [], []
    for name, (table, columns) in OUTPUTS.items():
        source = ref / f"{table}.json"
        source_path = source.relative_to(root).as_posix()
        if not source.exists():
            print(f"[FAIL] missing {source_path}")
            return 1
        source_sha = _sha(source.read_bytes())
        if recorded.get(source_path) != source_sha:
            print(f"[FAIL] {source_path} does not match data/manifest.json")
            return 1
        data = convert(source, columns)
        outputs.append((ref / name, data))
        derived.append({"source": f"derived from CSO {table}", "path": f"data/ref/{name}",
                        "bytes": len(data), "sha256": _sha(data), "rows": data.count(b"\n") - 1,
                        "source_path": source_path, "source_sha256": source_sha,
                        "script": "script/prepare_ref.py"})
    for path, data in outputs:
        path.write_bytes(data)
    manifest["derived"] = derived
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    for e in derived:
        print(f"[OK]   {e['path']}: {e['rows']:,} rows, sha256 {e['sha256'][:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

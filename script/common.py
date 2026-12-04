"""Shared helpers: paths, PPR CSV loading and JSON-stat parsing.

Nothing here assumes facts about the data that have not been checked:
encodings, header labels and flag values are detected and reported,
and unexpected values are surfaced instead of silently coerced.
"""
from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
REF_DIR = ROOT / "data" / "ref"
DOCS_DIR = ROOT / "docs"
MANIFEST = ROOT / "data" / "manifest.json"

PPR_CSV_DEFAULT = RAW_DIR / "PPR-ALL.csv"

# Header matching is by normalised prefix so that small label changes
# (e.g. "Postal Code" vs "Eircode", a mangled euro sign in "Price (€)")
# are detected rather than breaking the load.
HEADER_RULES = [
    ("date_raw", lambda h: h.startswith("date of sale")),
    ("address", lambda h: h == "address"),
    ("postal_code", lambda h: h.startswith("postal code")),
    ("eircode", lambda h: h.startswith("eircode")),
    ("county", lambda h: h == "county"),
    ("price_raw", lambda h: h.startswith("price")),
    ("nfmp_raw", lambda h: h.startswith("not full market")),
    ("vat_excl_raw", lambda h: h.startswith("vat exclusive")),
    ("description", lambda h: h.startswith("description of property")),
    ("size_desc", lambda h: h.startswith("property size")),
]
REQUIRED = ["date_raw", "address", "county", "price_raw", "nfmp_raw",
            "vat_excl_raw", "description"]
OPTIONAL = ["postal_code", "eircode", "size_desc"]


@dataclass
class EncodingInfo:
    encoding: str
    has_utf8_bom: bool
    bytes_ge_0x80: int
    euro_bytes_cp1252: int  # occurrences of 0x80 (euro sign in cp1252)
    notes: list[str] = field(default_factory=list)


def detect_encoding(raw: bytes) -> EncodingInfo:
    """UTF-8 (strict) if it decodes, else cp1252 (strict), else latin-1."""
    bom = raw.startswith(b"\xef\xbb\xbf")
    hi = sum(1 for b in raw if b >= 0x80)
    euro = raw.count(b"\x80")
    notes: list[str] = []
    try:
        raw.decode("utf-8")
        enc = "utf-8-sig" if bom else "utf-8"
    except UnicodeDecodeError as e:
        notes.append(f"not valid UTF-8 (first error at byte {e.start})")
        try:
            raw.decode("cp1252")
            enc = "cp1252"
        except UnicodeDecodeError as e2:
            notes.append(f"not valid cp1252 (byte {e2.start}); falling back to latin-1")
            enc = "latin-1"
    return EncodingInfo(enc, bom, hi, euro, notes)


def map_headers(headers: list[str]) -> tuple[dict[str, str], list[str]]:
    """Return {original_header: canonical_name} and the list of unmapped headers."""
    mapping, unmapped = {}, []
    for h in headers:
        hn = re.sub(r"\s+", " ", h.strip().lower())
        for name, rule in HEADER_RULES:
            if rule(hn) and name not in mapping.values():
                mapping[h] = name
                break
        else:
            unmapped.append(h)
    return mapping, unmapped


def read_ppr_text(path: Path) -> tuple[str, EncodingInfo]:
    raw = path.read_bytes()
    info = detect_encoding(raw)
    return raw.decode(info.encoding), info


def load_ppr(path: Path = PPR_CSV_DEFAULT) -> tuple[pd.DataFrame, dict]:
    """Load the PPR CSV as strings, add parsed columns, return (df, meta).

    Parsed columns (raw columns are kept untouched):
      row_id      1-based data-row number in the file (for local look-ups)
      sale_date   datetime64 (NaT if not dd/mm/yyyy)
      price       float (NaN if unparseable)
      nfmp, vat_excl  True/False, or <NA> for unexpected values
    """
    text, enc = read_ppr_text(path)
    df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    # the copy without addresses (make_release_data.py): its two hashes stand in for the address
    # (normalised) and for the Eircode (address as written), which keeps both comparisons the same
    if "Address key SHA-256" in df.columns:
        df = df.rename(columns={"Address key SHA-256": "Address", "Address SHA-256": "Eircode"})
    mapping, unmapped = map_headers(list(df.columns))
    missing = [c for c in REQUIRED if c not in mapping.values()]
    if missing:
        raise ValueError(f"PPR CSV is missing required columns {missing}; "
                         f"headers found: {list(df.columns)}")
    original_headers = list(df.columns)
    df = df.rename(columns=mapping)
    df.insert(0, "row_id", range(1, len(df) + 1))
    df["sale_date"] = pd.to_datetime(df["date_raw"].str.strip(),
                                     format="%d/%m/%Y", errors="coerce")
    df["price"] = parse_price(df["price_raw"])
    df["nfmp"] = parse_yes_no(df["nfmp_raw"])
    df["vat_excl"] = parse_yes_no(df["vat_excl_raw"])
    meta = {
        "path": str(path),
        "encoding": enc,
        "original_headers": original_headers,
        "header_mapping": mapping,
        "unmapped_headers": unmapped,
        "missing_optional": [c for c in OPTIONAL if c not in mapping.values()],
        "rows": len(df),
    }
    return df, meta


PRICE_STRIP = re.compile(r"[€\u0080\s,]")


def parse_price(s: pd.Series) -> pd.Series:
    cleaned = s.str.replace(PRICE_STRIP, "", regex=True)
    cleaned = cleaned.where(cleaned.str.fullmatch(r"\d+(\.\d+)?"), None)
    return pd.to_numeric(cleaned, errors="coerce")


def parse_yes_no(s: pd.Series) -> pd.Series:
    v = s.str.strip().str.lower()
    out = pd.Series(pd.NA, index=s.index, dtype="boolean")
    out[v.isin(["yes"])] = True
    out[v.isin(["no"])] = False
    return out


def normalise_address(s: pd.Series) -> pd.Series:
    return (s.str.upper()
             .str.replace(r"[^0-9A-ZÁÉÍÓÚ]+", " ", regex=True)
             .str.replace(r"\s+", " ", regex=True)
             .str.strip())


# Description of Property -> new / second-hand, value by value (the labels
# observed in the register, including Irish and one with a mangled encoding).
# Any other value stays missing instead of being guessed.
DWELLING_STATUS = {
    "New Dwelling house /Apartment": "new",
    "Second-Hand Dwelling house /Apartment": "second-hand",
    "Teach/Árasán Cónaithe Nua": "new",
    "Teach/?ras?n C?naithe Nua": "new",
    "Teach/Árasán Cónaithe Atháimhe": "second-hand",
}


def dwelling_status(s: pd.Series) -> pd.Series:
    return s.map(DWELLING_STATUS)


# --------------------------------------------------------------------------
# JSON-stat 2.0 (CSO PxStat)
# --------------------------------------------------------------------------

def _category_codes(cat: dict) -> list[str]:
    idx = cat.get("index")
    if idx is None:  # single-category dimension may omit index
        return list(cat["label"].keys())
    if isinstance(idx, list):
        return idx
    return [k for k, _ in sorted(idx.items(), key=lambda kv: kv[1])]


def jsonstat_shape(doc: dict) -> tuple[list[str], list[int]]:
    return list(doc["id"]), list(doc["size"])


def jsonstat_to_df(doc: dict) -> pd.DataFrame:
    """Flatten a JSON-stat 2.0 dataset into a tidy DataFrame.

    One column per dimension with the category *label*, a `<dim>_code`
    column with the category code, and `value`.
    """
    ids, sizes = jsonstat_shape(doc)
    n = 1
    for s in sizes:
        n *= s
    values = doc["value"]
    if isinstance(values, dict):  # sparse form
        dense = [None] * n
        for k, v in values.items():
            dense[int(k)] = v
        values = dense
    if len(values) != n:
        raise ValueError(f"JSON-stat value length {len(values)} != product of sizes {n}")
    cols: dict[str, list] = {}
    # Build the cartesian index in row-major order (last dimension fastest).
    codes_per_dim = []
    labels_per_dim = []
    for d in ids:
        cat = doc["dimension"][d]["category"]
        codes = _category_codes(cat)
        codes_per_dim.append(codes)
        labels_per_dim.append([cat.get("label", {}).get(c, c) for c in codes])
    import itertools
    combos = itertools.product(*[range(s) for s in sizes])
    rows = list(combos)
    for j, d in enumerate(ids):
        label = doc["dimension"][d].get("label", d)
        cols[f"{label}_code"] = [codes_per_dim[j][r[j]] for r in rows]
        cols[label] = [labels_per_dim[j][r[j]] for r in rows]
    cols["value"] = values
    return pd.DataFrame(cols)


def load_jsonstat(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


PERIOD_RE = re.compile(r"^(\d{4})M?(\d{2})$")


def month_code_to_period(code: str) -> pd.Period | None:
    m = PERIOD_RE.match(str(code))
    if not m:
        return None
    return pd.Period(year=int(m.group(1)), month=int(m.group(2)), freq="M")


# --------------------------------------------------------------------------
# Markdown helper (avoids a tabulate dependency)
# --------------------------------------------------------------------------

def md_table(df: pd.DataFrame, index: bool = True, floatfmt: str = "{:,.1f}") -> str:
    if index:
        d = df.reset_index()
        d[d.columns[0]] = d[d.columns[0]].astype(str)  # years/labels: no thousands separator
    else:
        d = df
    def fmt(x):
        if isinstance(x, float):
            if pd.isna(x):
                return ""
            return floatfmt.format(x)
        if isinstance(x, (int,)) and not isinstance(x, bool):
            return f"{x:,}"
        return str(x).replace("|", "\\|").replace("\n", " ")
    head = "| " + " | ".join(str(c) for c in d.columns) + " |"
    sep = "|" + "|".join("---" for _ in d.columns) + "|"
    body = ["| " + " | ".join(fmt(v) for v in row) + " |" for row in d.itertuples(index=False)]
    return "\n".join([head, sep, *body])


def count_csv_fields(text: str) -> tuple[list[str], int, list[int]]:
    """Parse with the csv module; return header, number of data rows,
    and the 1-based numbers of rows whose field count differs from the header."""
    reader = csv.reader(io.StringIO(text))
    header = next(reader)
    bad, n = [], 0
    for n, row in enumerate(reader, start=1):
        if len(row) != len(header):
            bad.append(n)
    return header, n, bad

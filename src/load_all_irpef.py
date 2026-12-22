"""Load every yearly IRPEF file, keep Sicily and store it in SQLite."""
import csv
import re
import sqlite3
import unicodedata
from pathlib import Path

import pandas as pd

RAW = Path("data/raw")
DB = Path("data/madonie.db")
NEEDED = {"Anno di imposta", "Denominazione Comune", "Sigla Provincia", "Regione"}

MUNICIPALITIES = [
    "Caltavuturo", "Castelbuono", "Castellana Sicula", "Cefalu", "Collesano",
    "Geraci Siculo", "Gratteri", "Isnello", "Petralia Soprana",
    "Petralia Sottana", "Polizzi Generosa", "Pollina",
    "San Mauro Castelverde", "Scillato", "Sclafani Bagni",
]


def normalise(name: str) -> str:
    """Uppercase, without accents or apostrophes."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return ascii_name.upper().replace("'", "").strip()


def canonical(column: str) -> str:
    """One name for the same variable across years."""
    name = " ".join(column.split()).replace("\u00e0", "a'")
    name = re.sub(r"\s*\((comprensivo|compresi)[^)]*\)", "", name)
    name = name.replace("Reddito spettanza imprenditore",
                        "Reddito di spettanza dell'imprenditore in contabilita'")
    name = name.replace(" e assimilati", "").replace("addizionale IRPEF", "addizionale")
    if name == "Codice Istat":
        return "Codice Istat Comune"
    if name.endswith(" - Ammontare"):
        name += " in euro"
    return name


def check_extra_fields(path: Path) -> None:
    """Warn if rows hold data beyond the last header column."""
    if path.suffix.lower() != ".csv":
        return
    with open(path, encoding="latin-1", newline="") as f:
        rows = csv.reader(f, delimiter=";")
        width = len(next(rows))
        bad = sum(any(v.strip() for v in row[width:]) for row in rows)
    if bad:
        print(f"WARNING {path.name}: {bad} rows have values with no column name")


def read_file(path: Path) -> pd.DataFrame:
    """Read a .csv file, or a .zip holding one CSV."""
    options = {"sep": ";", "dtype": str, "index_col": False}
    try:
        df = pd.read_csv(path, encoding="utf-8-sig", **options)
    except UnicodeDecodeError:
        df = pd.read_csv(path, encoding="latin-1", **options)
    df.columns = df.columns.str.strip()
    df = df.loc[:, (df.columns != "") & ~df.columns.str.startswith("Unnamed")]
    df = df.rename(columns=canonical)
    if df.columns.duplicated().any():
        raise SystemExit(f"{path.name}: two columns map to the same name")
    return df


def main() -> None:
    files = sorted(p for p in RAW.iterdir() if p.suffix.lower() in (".csv", ".zip"))
    if not files:
        raise SystemExit(f"No files in {RAW}")

    wanted = {normalise(m) for m in MUNICIPALITIES}
    frames, columns = [], {}

    for path in files:
        check_extra_fields(path)
        df = read_file(path)
        if missing := NEEDED - set(df.columns):
            print(f"SKIPPED {path.name}: missing columns {sorted(missing)}")
            continue

        year = int(df["Anno di imposta"].dropna().iloc[0])
        if year in columns:
            raise SystemExit(f"Year {year} appears twice (second file: {path.name})")
        columns[year] = set(df.columns)

        sicily = df[df["Regione"].fillna("").str.strip().str.upper() == "SICILIA"].copy()
        sicily["is_madonie"] = (
            sicily["Denominazione Comune"].fillna("").map(normalise).isin(wanted)
            & (sicily["Sigla Provincia"] == "PA")
        )
        print(f"{year} ({path.name}): {len(sicily)} Sicilian rows, "
              f"{sicily['is_madonie'].sum()}/15 Madonie")
        frames.append(sicily)

    if not frames:
        raise SystemExit("No file could be loaded")

    years = sorted(columns)
    gaps = sorted(set(range(years[0], years[-1] + 1)) - set(years))
    print(f"\nYears: {years[0]}-{years[-1]}, missing: {gaps or 'none'}")

    common = set.intersection(*columns.values())
    every = set.union(*columns.values())
    for col in sorted(every - common):
        present = [y for y in years if col in columns[y]]
        print(f"Column '{col}': only in {len(present)} years ({present[0]}-{present[-1]})")

    data = pd.concat(frames, ignore_index=True)

    # Amounts and counts become numbers; codes and names stay text.
    for col in data.columns:
        if col in ("Anno di imposta", "Numero contribuenti") or col.endswith(("Frequenza", "in euro")):
            data[col] = pd.to_numeric(data[col].str.replace(",", "."), errors="coerce")

    with sqlite3.connect(DB) as con:
        data.to_sql("irpef", con, if_exists="replace", index=False)
    print(f"Saved {len(data)} rows to {DB}")


if __name__ == "__main__":
    main()

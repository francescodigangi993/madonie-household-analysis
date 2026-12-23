"""Checks A1, A2, A4, A5, A6 directly on the raw MEF files (standard library only).

Run from the project root:  python src/02.check_raw.py
Writes the report to output/check_raw.txt
"""
import csv
import io
import unicodedata
import zipfile
from pathlib import Path

SICILY = {"AG", "CL", "CT", "EN", "ME", "PA", "RG", "SR", "TP"}
MADONIE = {
    "CALTAVUTURO", "CASTELBUONO", "CASTELLANA SICULA", "CEFALU", "COLLESANO",
    "GERACI SICULO", "GRATTERI", "ISNELLO", "PETRALIA SOPRANA",
    "PETRALIA SOTTANA", "POLIZZI GENEROSA", "POLLINA",
    "SAN MAURO CASTELVERDE", "SCILLATO", "SCLAFANI BAGNI",
}


def normalise(name):
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return text.upper().replace("'", "").strip()


def decode(raw):
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def files(folder):
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() == ".csv":
            yield path.name, decode(path.read_bytes())
        elif path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as archive:
                for name in archive.namelist():
                    if name.lower().endswith(".csv"):
                        yield f"{path.name}:{name}", decode(archive.read(name))


def number(cell):
    try:
        return float(cell.strip().replace(",", "."))
    except ValueError:
        return 0.0


def analyse(text):
    rows = csv.reader(io.StringIO(text), delimiter=";")
    header = [h.strip() for h in next(rows)]
    col = {h: i for i, h in enumerate(header) if h}
    sicily, long_rows, long_with_data = [], 0, 0
    for row in rows:
        extra = row[len(header):]
        if extra:
            long_rows += 1
            long_with_data += any(c.strip() for c in extra)
        row = row + [""] * (len(header) - len(row))
        if row[col["Sigla Provincia"]].strip() in SICILY:
            sicily.append(row)
    return header, col, sicily, long_rows, long_with_data


def main():
    out, towns = [], {}
    for name, text in files(Path("data/raw")):
        header, col, sicily, long_rows, long_with_data = analyse(text)
        if not sicily:
            out.append(f"\n{name}: no Sicilian rows, check the format")
            continue
        year = sicily[0][col["Anno di imposta"]].strip()
        local = [r for r in sicily
                 if r[col["Sigla Provincia"]].strip() == "PA"
                 and normalise(r[col["Denominazione Comune"]]) in MADONIE]
        rest = [r for r in sicily if r not in local]
        towns[year] = {r[col["Denominazione Comune"]].strip() for r in sicily}

        out.append(f"\n===== {year}  ({name})")
        out.append(f"Sicilian rows {len(sicily)}, Madonie {len(local)}/15")
        out.append(f"A6 rows with extra fields {long_rows}, of which with data {long_with_data}")

        out.append("A1/A2 employee and pension columns: % of taxpayers (Madonie | rest), mean euro")
        people = col.get("Numero contribuenti")
        for h in header:
            low = h.lower()
            if not ("frequenza" in low and ("dipendente" in low or "pension" in low)):
                continue
            amount = next((a for a in col if a.lower().startswith(
                low.rsplit("-", 1)[0].strip() + " - ammontare")), None)
            parts = []
            for group in (local, rest):
                n = sum(number(r[col[h]]) for r in group)
                base = sum(number(r[people]) for r in group) if people is not None else 0
                total = sum(number(r[col[amount]]) for r in group) if amount else 0
                share = f"{n / base * 100:.1f}%" if base else "?"
                mean = f"{total / n:.0f}" if n and amount else "?"
                parts.append(f"{share} {mean}")
            out.append(f"  [{h.rsplit('-', 1)[0].strip()}]  {parts[0]} | {parts[1]}")

        pairs = []
        for h in header:
            low = h.lower()
            if low.startswith("reddito complessivo") and "frequenza" in low and any(
                    k in low for k in (" da ", "oltre")):
                stem = low.rsplit("-", 1)[0].strip()
                amount = next((a for a in col if a.lower().startswith(stem + " - ammontare")), None)
                if amount:
                    pairs.append((col[h], col[amount]))
        for label, group in (("Madonie", local), ("rest", rest)):
            cells = [(r[f].strip(), r[a].strip()) for r in group for f, a in pairs]
            if cells:
                both = sum(not f and not a for f, a in cells)
                one = sum(bool(f) != bool(a) for f, a in cells)
                out.append(f"A5 {label}: brackets {len(pairs)}, empty {both / len(cells) * 100:.1f}%, "
                           f"only one of count/amount empty {one}")

    years = sorted(towns)
    out.append("\n===== A4 municipalities added or removed between years")
    for before, after in zip(years, years[1:]):
        added, removed = towns[after] - towns[before], towns[before] - towns[after]
        if added or removed:
            out.append(f"{before} -> {after}: added {sorted(added)}, removed {sorted(removed)}")

    report = "\n".join(out)
    Path("output").mkdir(exist_ok=True)
    Path("output/check_raw.txt").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()

"""Population of the Madonie (2002-2019) and its link with taxpayers."""
import sqlite3
import unicodedata
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

DB = Path("data/madonie.db")
DEMO = Path("data/demo")
PREFIX = "Ricostruzione della popolazione 2002-2019 "
# File names that are shorter than the official municipality name.
ALIASES = {"POLIZZI": "POLIZZI GENEROSA", "SAN MAURO": "SAN MAURO CASTELVERDE"}
PROVINCE = "PROV PALERMO"
BRACKETS = [
    "da 0 a 10000", "da 10000 a 15000", "da 15000 a 26000", "da 26000 a 55000",
    "da 55000 a 75000", "da 75000 a 120000", "oltre 120000",
]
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


def read_file(path: Path) -> pd.DataFrame:
    """One ISTAT file -> long table (area, year, age, people), both sexes."""
    name = normalise(path.stem.removeprefix(PREFIX).replace("_", " "))
    raw = pd.read_csv(path, dtype={"Età": str}, encoding="utf-8-sig")
    values = raw.set_index(["Età", "Sesso"]).astype(int)

    # Internal checks: males + females = total, and ages add up to the total row.
    by_sex = values.drop("Totale", level="Sesso").groupby(level="Età").sum()
    total = values.xs("Totale", level="Sesso")
    if not by_sex.equals(total.sort_index()):
        raise SystemExit(f"{path.name}: males + females differ from total")
    ages = total.drop("Totale")
    if not (ages.sum() == total.loc["Totale"]).all():
        raise SystemExit(f"{path.name}: ages do not add up to the total row")

    ages.index = ages.index.str.replace(" e oltre", "").astype(int)
    ages.index.name, ages.columns.name = "age", "year"
    long = ages.stack().rename("people").reset_index()
    long["year"] = long["year"].astype(int)
    long["area"] = ALIASES.get(name, name)
    return long


def load() -> pd.DataFrame:
    data = pd.concat(map(read_file, sorted(DEMO.glob("*.csv"))), ignore_index=True)
    expected = {normalise(m) for m in MUNICIPALITIES} | {PROVINCE}
    found = set(data["area"])
    if found != expected:
        raise SystemExit(f"Missing: {expected - found}; unexpected: {found - expected}")
    if data.duplicated(["area", "year", "age"]).any():
        raise SystemExit("Same area loaded twice")
    return data


def by_year(df: pd.DataFrame, low=0, high=100) -> pd.Series:
    return df[df["age"].between(low, high)].groupby("year")["people"].sum()


def main() -> None:
    pop = load()
    with sqlite3.connect(DB) as con:
        pop.to_sql("population", con, if_exists="replace", index=False)
        irpef = pd.read_sql("SELECT * FROM irpef", con)

    towns = pop[pop["area"] != PROVINCE]
    no_cefalu = towns[towns["area"] != "CEFALU"]
    province = pop[pop["area"] == PROVINCE].set_index(["year", "age"])["people"]
    # The province file includes the city of Palermo, so this group does too.
    rest = province.sub(towns.groupby(["year", "age"])["people"].sum()).reset_index()
    groups = {"Madonie": towns, "Madonie no Cefalu": no_cefalu, "Rest of province": rest}

    summary = {}
    for label, df in groups.items():
        total = by_year(df)
        summary[label] = pd.DataFrame({
            "population": total,
            "index": total / total.iloc[0] * 100,
            "under15_%": by_year(df, 0, 14) / total * 100,
            "over65_%": by_year(df, 65) / total * 100,
        })
        print(f"\n{label.upper()}")
        print(summary[label].round(1).to_string())

    # Taxpayers against residents. Province of Palermo only: there is no
    # population file for the whole of Sicily yet.
    irpef = irpef[irpef["Sigla Provincia"] == "PA"].rename(columns={"Anno di imposta": "year"})
    irpef["area"] = irpef["Denominazione Comune"].map(normalise)
    irpef["declared"] = irpef[
        [f"Reddito complessivo {b} euro - Ammontare in euro" for b in BRACKETS]
    ].sum(axis=1)
    years = sorted(pop["year"].unique())
    irpef = irpef[irpef["year"].isin(years)]
    if set(irpef["year"]) != set(years):
        raise SystemExit("IRPEF data do not cover all population years")

    madonie = irpef["is_madonie"] == 1
    tax_groups = {
        "Madonie": irpef[madonie],
        "Madonie no Cefalu": irpef[madonie & (irpef["area"] != "CEFALU")],
        "Rest of province": irpef[~madonie],
    }
    first, last = years[0], years[-1]
    print(f"\nCHANGE {first}-{last} (%): taxpayers = residents x taxpayers per resident")
    rows, per_head = {}, {}
    for label, df in tax_groups.items():
        sums = df.groupby("year")[["Numero contribuenti", "declared"]].sum()
        taxpayers = sums["Numero contribuenti"]
        per_head[label] = sums["declared"] / by_year(groups[label])
        row = {"taxpayers": (taxpayers[last] / taxpayers[first] - 1) * 100}
        # Two age limits, to see whether the choice matters.
        for age in (15, 20):
            adults = by_year(groups[label], age)
            rate = taxpayers / adults * 100
            row[f"residents_{age}+"] = (adults[last] / adults[first] - 1) * 100
            row[f"per_100_{age}+_{first}"] = rate[first]
            row[f"per_100_{age}+_{last}"] = rate[last]
        row["declared_per_resident_nominal"] = (
            per_head[label][last] / per_head[label][first] - 1) * 100
        rows[label] = row
    print(pd.DataFrame(rows).round(1).to_string())

    gap = pd.DataFrame({
        label: (per_head[label] / per_head["Rest of province"] - 1) * 100
        for label in ("Madonie", "Madonie no Cefalu")
    })
    print("\nDeclared income per RESIDENT, gap vs rest of province (%)")
    print(gap.round(1).to_string())

    print(f"\nMUNICIPALITIES, {first} -> {last}")
    table = {}
    for area, df in towns.groupby("area"):
        total, old = by_year(df), by_year(df, 65)
        table[area] = {
            "population": total[last],
            "change_%": (total[last] / total[first] - 1) * 100,
            f"over65_{first}": old[first] / total[first] * 100,
            f"over65_{last}": old[last] / total[last] * 100,
        }
    print(pd.DataFrame(table).T.sort_values("change_%").round(1).to_string())

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for label, table in summary.items():
        axes[0].plot(table["index"], label=label)
        axes[1].plot(table["over65_%"], label=label)
    axes[0].set_title(f"Resident population ({first} = 100)")
    axes[1].set_title("Residents aged 65 and over (%)")
    for ax in axes:
        ax.xaxis.get_major_locator().set_params(integer=True)
        ax.set_xlabel("Year (1 January)")
        ax.legend()
    fig.text(0.01, 0.01, "Source: ISTAT, demo.istat.it, population reconstruction 2002-2019")
    Path("output").mkdir(exist_ok=True)
    plt.tight_layout(rect=(0, 0.03, 1, 1))
    plt.savefig("output/demography.png", dpi=150)
    print("\nChart saved to output/demography.png")


if __name__ == "__main__":
    main()

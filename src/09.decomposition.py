"""Which income sources explain the change in the gap with the rest of Sicily?

Mean income = sum over sources of (share of taxpayers with that source x mean
amount of the source) + residual. Each source's part of the gap is split into
a "share" effect and an "amount" effect (symmetric split, so parts add up).
"""
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

YEAR = "Anno di imposta"
BRACKETS = [
    "da 0 a 10000", "da 10000 a 15000", "da 15000 a 26000", "da 26000 a 55000",
    "da 55000 a 75000", "da 75000 a 120000", "oltre 120000",
]
# Columns that make up each source. The names used by MEF change over time:
# whatever is missing in a year is simply empty.
SOURCES = {
    "employee": ["Reddito da lavoro dipendente",
                 "Reddito da lavoro dipendente e pensione"],  # 2000-2001 only
    "pension": ["Reddito da pensione"],
    "self_employed": ["Reddito da lavoro autonomo",  # 2006 onwards
                      "Reddito da lavoro autonomo sez.E-IA",
                      "Reddito da lavoro autonomo sez.E-IB",
                      "Reddito da lavoro autonomo sez.E-II"],
    "business": ["Reddito di spettanza dell'imprenditore in contabilita' ordinaria",
                 "Reddito di spettanza dell'imprenditore in contabilita' semplificata",
                 "Reddito da partecipazione"],
    "property": ["Reddito da fabbricati"],
}
PERIODS = [(2000, 2024), (2002, 2024), (2000, 2012), (2012, 2024)]


def totals(df: pd.DataFrame) -> pd.DataFrame:
    """Per year: taxpayers, total income, and count and amount of each source."""
    def add(columns):
        return df[[c for c in columns if c in df]].sum(axis=1)

    out = pd.DataFrame({
        YEAR: df[YEAR],
        "n": add(f"Reddito complessivo {b} euro - Frequenza" for b in BRACKETS),
        "income": add(f"Reddito complessivo {b} euro - Ammontare in euro" for b in BRACKETS),
    })
    for source, names in SOURCES.items():
        out[f"{source}_n"] = add(f"{n} - Frequenza" for n in names)
        out[f"{source}_amount"] = add(f"{n} - Ammontare in euro" for n in names)
    return out.groupby(YEAR).sum()


def decompose(area: pd.Series, rest: pd.Series) -> pd.DataFrame:
    """Gap of one year, in % of the rest's mean, by source."""
    mean_area, mean_rest = area["income"] / area["n"], rest["income"] / rest["n"]
    rows = {}
    for source in SOURCES:
        share = [x[f"{source}_n"] / x["n"] for x in (area, rest)]
        amount = [x[f"{source}_amount"] / x[f"{source}_n"] for x in (area, rest)]
        rows[source] = {
            "share": (share[0] - share[1]) * sum(amount) / 2,
            "amount": (amount[0] - amount[1]) * sum(share) / 2,
        }
    table = pd.DataFrame(rows).T
    # What the listed sources do not cover (land, capital, other income,
    # suppressed cells, rounding).
    table.loc["residual"] = [0.0, mean_area - mean_rest - table.values.sum()]
    table = table / mean_rest * 100
    table["total"] = table["share"] + table["amount"]
    return table


def main() -> None:
    with sqlite3.connect("data/madonie.db") as con:
        data = pd.read_sql("SELECT * FROM irpef", con)

    madonie = data["is_madonie"] == 1
    cefalu = madonie & data["Denominazione Comune"].str.upper().str.startswith("CEFAL")
    rest = totals(data[~madonie])

    results = {}
    for label, mask in {"Madonie": madonie, "Madonie no Cefalu": madonie & ~cefalu}.items():
        area = totals(data[mask])
        for start, end in PERIODS:
            first = decompose(area.loc[start], rest.loc[start])
            last = decompose(area.loc[end], rest.loc[end])
            change = last - first
            results[label, start, end] = change
            print(f"\n{label.upper()} {start}-{end}: gap "
                  f"{first['total'].sum():.1f}% -> {last['total'].sum():.1f}% "
                  f"(change {change['total'].sum():+.1f} points)")
            table = pd.concat(
                {str(start): first["total"], str(end): last["total"]}, axis=1)
            print(table.join(change.add_prefix("change_")).round(1).to_string())

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    for ax, label in zip(axes, ["Madonie", "Madonie no Cefalu"]):
        change = results[label, 2000, 2024]
        change[["share", "amount"]].plot.barh(stacked=True, ax=ax)
        ax.plot(change["total"], range(len(change)), "kD", label="total")
        ax.axvline(0, color="black", linewidth=0.8)
        ax.set_title(f"{label}: {change['total'].sum():+.1f} points")
        ax.set_xlabel("Contribution to the change in the gap (points)")
        ax.legend()
    axes[0].invert_yaxis()
    fig.suptitle("Gap with the rest of Sicily, 2000-2024: where the change comes from")
    fig.text(0.01, 0.01, "Source: MEF, IRPEF returns by municipality")
    Path("output").mkdir(exist_ok=True)
    plt.tight_layout(rect=(0, 0.03, 1, 1))
    plt.savefig("output/decomposition.png", dpi=150)
    print("\nChart saved to output/decomposition.png")


if __name__ == "__main__":
    main()

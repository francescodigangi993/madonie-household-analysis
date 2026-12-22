"""How are taxpayers spread across income brackets? Madonie vs rest of Sicily.

Bracket limits are in NOMINAL euros: inflation alone moves people upwards, so
compare the areas within the same year rather than the levels across years.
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
BANDS = {
    "0-10k": BRACKETS[:1], "10-15k": BRACKETS[1:2], "15-26k": BRACKETS[2:3],
    "26-55k": BRACKETS[3:4], "over_55k": BRACKETS[4:],
}


def column(bracket: str, kind: str) -> str:
    return f"Reddito complessivo {bracket} euro - {kind}"


def gini(counts, amounts) -> float:
    """Gini from grouped data. It ignores inequality inside each bracket,
    so it is a lower bound of the true index."""
    people = counts.cumsum() / counts.sum()
    income = amounts.cumsum() / amounts.sum()
    previous_people = people.shift(fill_value=0)
    previous_income = income.shift(fill_value=0)
    return 1 - ((people - previous_people) * (income + previous_income)).sum()


def describe(df: pd.DataFrame) -> pd.DataFrame:
    frequency = [column(b, "Frequenza") for b in BRACKETS]
    amount = [column(b, "Ammontare in euro") for b in BRACKETS]
    totals = df.groupby(YEAR)[frequency + amount].sum()
    people = totals[frequency].sum(axis=1)
    out = pd.DataFrame({
        band: totals[[column(b, "Frequenza") for b in brackets]].sum(axis=1) / people * 100
        for band, brackets in BANDS.items()
    })
    out["gini"] = [
        gini(pd.Series(row[frequency].values), pd.Series(row[amount].values))
        for _, row in totals.iterrows()
    ]
    return out


def main() -> None:
    with sqlite3.connect("data/madonie.db") as con:
        data = pd.read_sql("SELECT * FROM irpef", con)

    madonie = data["is_madonie"] == 1
    cefalu = madonie & data["Denominazione Comune"].str.upper().str.startswith("CEFAL")
    groups = {
        "Madonie": data[madonie],
        "Madonie no Cefalu": data[madonie & ~cefalu],
        "Rest of Sicily": data[~madonie],
    }
    results = {label: describe(df) for label, df in groups.items()}
    for label, table in results.items():
        print(f"\n{label.upper()} (share of taxpayers, %)")
        print(table.round({c: 1 for c in BANDS} | {"gini": 3}).to_string())

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
    panels = {"0-10k": "Under 10,000 euros (%)", "over_55k": "Over 55,000 euros (%)",
              "gini": "Gini index (lower bound)"}
    for ax, (key, title) in zip(axes, panels.items()):
        for label, table in results.items():
            ax.plot(table[key], label=label)
        ax.set_title(title)
        ax.set_xlabel("Tax year")
        ax.legend()
    fig.text(0.01, 0.01, "Source: MEF, IRPEF returns. Bracket limits in nominal euros.")
    Path("output").mkdir(exist_ok=True)
    plt.tight_layout(rect=(0, 0.03, 1, 1))
    plt.savefig("output/distribution.png", dpi=150)
    print("\nChart saved to output/distribution.png")


if __name__ == "__main__":
    main()

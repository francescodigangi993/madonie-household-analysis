"""Does the Madonie income gap survive different choices?"""
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

BRACKETS = [
    "da 0 a 10000", "da 10000 a 15000", "da 15000 a 26000", "da 26000 a 55000",
    "da 55000 a 75000", "da 75000 a 120000", "oltre 120000",
]
YEAR = "Anno di imposta"

with sqlite3.connect("data/madonie.db") as con:
    data = pd.read_sql("SELECT * FROM irpef", con)

data["br_amount"] = data[[f"Reddito complessivo {b} euro - Ammontare in euro" for b in BRACKETS]].sum(axis=1)
data["br_count"] = data[[f"Reddito complessivo {b} euro - Frequenza" for b in BRACKETS]].sum(axis=1)

madonie = data["is_madonie"] == 1
cefalu = madonie & data["Denominazione Comune"].str.upper().str.startswith("CEFAL")
groups = {"all": madonie, "no_cefalu": madonie & ~cefalu}
rest = data[~madonie]


def mean(df, amount, count):
    totals = df.groupby(YEAR)[[amount, count]].sum()
    return totals[amount] / totals[count]


measures = {
    "brackets": ("br_amount", "br_count"),
    "taxable": ("Reddito imponibile - Ammontare in euro", "Reddito imponibile - Frequenza"),
}
gaps = pd.DataFrame({
    f"{m}_{g}": (mean(data[mask], *cols) / mean(rest, *cols) - 1) * 100
    for m, cols in measures.items() for g, mask in groups.items()
})
print("Gap vs rest of Sicily (%)")
print(gaps.round(1).to_string())

print("\nTaxpayers (index, first year = 100)")
people = pd.DataFrame({
    "Madonie": data[madonie].groupby(YEAR)["Numero contribuenti"].sum(),
    "Rest of Sicily": rest.groupby(YEAR)["Numero contribuenti"].sum(),
})
print((people / people.iloc[0] * 100).round(1).to_string())

official = "Reddito complessivo - Ammontare in euro"
known = data.dropna(subset=[official])
print("\nRebuilt / official total, by area (1 = Madonie)")
sums = known.groupby([YEAR, "is_madonie"])[["br_amount", official]].sum()
print((sums["br_amount"] / sums[official]).round(4).to_string())

Path("output").mkdir(exist_ok=True)
ax = gaps.plot(figsize=(10, 5), marker="o", markersize=3)
ax.axhline(0, color="black", linewidth=0.8)
ax.set_title("Mean declared income: Madonie vs rest of Sicily")
ax.set_ylabel("Gap (%)")
ax.set_xlabel("Tax year")
plt.tight_layout()
plt.savefig("output/income_gap.png", dpi=150)
print("\nChart saved to output/income_gap.png")

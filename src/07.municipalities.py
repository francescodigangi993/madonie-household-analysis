"""Second comparison group (rest of Palermo province) and the 15 municipalities one by one."""
import sqlite3
import unicodedata
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

YEAR = "Anno di imposta"
NAME = "Denominazione Comune"
BRACKETS = [
    "da 0 a 10000", "da 10000 a 15000", "da 15000 a 26000", "da 26000 a 55000",
    "da 55000 a 75000", "da 75000 a 120000", "oltre 120000",
]
# FOI value of money (ISTAT), only the two years compared here: see real_income.py
INFLATION_2000_2024 = 1.715 / 1.092


def normalise(name):
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return ascii_name.upper().replace("'", "").strip()


with sqlite3.connect("data/madonie.db") as con:
    data = pd.read_sql("SELECT * FROM irpef", con)

data["amount"] = data[[f"Reddito complessivo {b} euro - Ammontare in euro" for b in BRACKETS]].sum(axis=1)
data["count"] = data[[f"Reddito complessivo {b} euro - Frequenza" for b in BRACKETS]].sum(axis=1)
data["town"] = data[NAME].map(normalise)

madonie = data["is_madonie"] == 1
province = (data["Sigla Provincia"] == "PA") & ~madonie & (data["town"] != "PALERMO")


def mean(rows):
    totals = rows.groupby(YEAR)[["amount", "count"]].sum()
    return totals["amount"] / totals["count"]


rest = mean(data[~madonie])
benchmarks = {"rest of Sicily": rest, "rest of Palermo province": mean(data[province])}

# B2: Madonie against both comparison groups
# Always shown with and without Cefalu
areas = {"Madonie": data[madonie], "no Cefalu": data[madonie & (data["town"] != "CEFALU")]}
gaps = pd.DataFrame({f"{a} vs {k}": (mean(rows_) / v - 1) * 100
                     for k, v in benchmarks.items() for a, rows_ in areas.items()})
print("Madonie gap (%) by comparison group")
print(gaps.round(1).to_string())
print("\nMunicipalities in the province group, per year:",
      sorted(data[province].groupby(YEAR).size().unique().tolist()))

# B3: each municipality against the rest of Sicily
rows = {}
for town, group in data[madonie].groupby("town"):
    income = mean(group)
    people = group.groupby(YEAR)["Numero contribuenti"].sum()
    official = group.dropna(subset=["Reddito complessivo - Ammontare in euro"])
    rows[town.title()] = {
        "gap_2000": (income[2000] / rest[2000] - 1) * 100,
        "gap_2024": (income[2024] / rest[2024] - 1) * 100,
        "real_growth_%": (income[2024] / (income[2000] * INFLATION_2000_2024) - 1) * 100,
        "taxpayers_change_%": (people[2024] / people[2000] - 1) * 100,
        "taxpayers_2024": people[2024],
        # how much of the official total the brackets recover (suppressed cells)
        "rebuilt/official": official["amount"].sum() / official["Reddito complessivo - Ammontare in euro"].sum(),
    }
towns = pd.DataFrame(rows).T
towns.insert(2, "change_points", towns["gap_2024"] - towns["gap_2000"])
towns = towns.sort_values("change_points", ascending=False)
print("\nMunicipalities (gap vs rest of Sicily, %), largest recovery first")
print(towns.round({c: 1 for c in towns.columns} | {"rebuilt/official": 3}).to_string())

Path("output").mkdir(exist_ok=True)
towns.to_csv("output/municipalities.csv")

ordered = towns.sort_values("gap_2024")
y = range(len(ordered))
fig, ax = plt.subplots(figsize=(9, 7))
ax.hlines(y, ordered["gap_2000"], ordered["gap_2024"], color="grey")
ax.scatter(ordered["gap_2000"], y, label="2000", color="silver")
ax.scatter(ordered["gap_2024"], y, label="2024", color="black")
ax.axvline(0, color="black", linewidth=0.8)
ax.set_yticks(list(y), ordered.index)
ax.set_title("Mean declared income: gap vs rest of Sicily, 2000 and 2024")
ax.set_xlabel("Gap (%)\nSource: MEF, IRPEF by municipality")
ax.legend()
plt.tight_layout()
plt.savefig("output/municipalities.png", dpi=150)
print("\nSaved output/municipalities.csv and output/municipalities.png")

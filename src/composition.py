"""Where does the convergence come from? Pensions against employee income."""
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

YEAR = "Anno di imposta"
SOURCES = {"employee": "Reddito da lavoro dipendente", "pension": "Reddito da pensione"}

with sqlite3.connect("data/madonie.db") as con:
    data = pd.read_sql("SELECT * FROM irpef", con)

data["area"] = data["is_madonie"].map({1: "Madonie", 0: "Rest"})

# 2000-2001 publish a separate "employee and pension" column: count it as
# employee income, which keeps the 2000-2002 series consistent.
for suffix in ("Frequenza", "Ammontare in euro"):
    column = f"{SOURCES['employee']} - {suffix}"
    combined = f"{SOURCES['employee']} e pensione - {suffix}"
    data[column] = data[column].add(data[combined], fill_value=0)

share, mean = {}, {}
for label, name in SOURCES.items():
    amount, count = f"{name} - Ammontare in euro", f"{name} - Frequenza"
    totals = data.groupby([YEAR, "area"])[[amount, count, "Numero contribuenti"]].sum(min_count=1)
    # % of taxpayers who receive this income, and its mean amount
    share[label] = (totals[count] / totals["Numero contribuenti"] * 100).unstack()
    mean[label] = (totals[amount] / totals[count]).unstack()

# 2007 employee figures break with 2006 and 2008 already in the source file:
# leave the year out (shown as a gap in the chart).
share["employee"].loc[2007] = float("nan")
mean["employee"].loc[2007] = float("nan")

for label in SOURCES:
    table = pd.DataFrame({
        "share_madonie_%": share[label]["Madonie"],
        "share_rest_%": share[label]["Rest"],
        "mean_gap_%": (mean[label]["Madonie"] / mean[label]["Rest"] - 1) * 100,
    })
    print(f"\n{label.upper()}")
    print(table.round(1).to_string())

fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
for label in SOURCES:
    axes[0].plot((share[label]["Madonie"] - share[label]["Rest"]), label=label)
    axes[1].plot((mean[label]["Madonie"] / mean[label]["Rest"] - 1) * 100, label=label)
axes[0].set_title("Share of taxpayers: Madonie minus rest (points)")
axes[1].set_title("Mean amount: gap vs rest (%)")
for ax in axes:
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Tax year")
    ax.legend()
Path("output").mkdir(exist_ok=True)
plt.tight_layout()
plt.savefig("output/composition.png", dpi=150)
print("\nChart saved to output/composition.png")

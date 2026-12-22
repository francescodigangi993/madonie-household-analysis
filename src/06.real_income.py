"""Mean declared income in constant 2024 euros: Madonie and rest of Sicily."""
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

YEAR = "Anno di imposta"
BASE_YEAR = 2024
BRACKETS = [
    "da 0 a 10000", "da 10000 a 15000", "da 15000 a 26000", "da 26000 a 55000",
    "da 55000 a 75000", "da 75000 a 120000", "oltre 120000",
]

# ISTAT, "Il valore della moneta in Italia dal 1861 al 2024", Prospetto 1:
# FOI index (excluding tobacco since 1992), value of money with 1913 = 1.
# Published figures multiplied by 10,000.
# https://www.istat.it/wp-content/uploads/2025/04/Nota_informativa_valore_moneta_2024.pdf
VALUE_OF_MONEY = dict(zip(range(2000, 2025), [
    1.715, 1.670, 1.630, 1.591, 1.560, 1.534, 1.504, 1.479, 1.432, 1.422,
    1.400, 1.363, 1.323, 1.308, 1.306, 1.307, 1.309, 1.294, 1.280, 1.274,
    1.278, 1.255, 1.161, 1.101, 1.092,
]))

with sqlite3.connect("data/madonie.db") as con:
    data = pd.read_sql("SELECT * FROM irpef", con)

data["amount"] = data[[f"Reddito complessivo {b} euro - Ammontare in euro" for b in BRACKETS]].sum(axis=1)
data["count"] = data[[f"Reddito complessivo {b} euro - Frequenza" for b in BRACKETS]].sum(axis=1)

madonie = data["is_madonie"] == 1
cefalu = madonie & data["Denominazione Comune"].str.upper().str.startswith("CEFAL")
groups = {"Madonie": madonie, "Madonie no Cefalu": madonie & ~cefalu, "Rest of Sicily": ~madonie}


def mean(mask):
    totals = data[mask].groupby(YEAR)[["amount", "count"]].sum()
    return totals["amount"] / totals["count"]


nominal = pd.DataFrame({name: mean(mask) for name, mask in groups.items()})
factor = pd.Series({y: VALUE_OF_MONEY[y] / VALUE_OF_MONEY[BASE_YEAR] for y in nominal.index})
real = nominal.mul(factor, axis=0)

print(f"Mean declared income, constant {BASE_YEAR} euros")
print(real.round().to_string())
print(f"\nReal index ({real.index[0]} = 100)")
print((real / real.iloc[0] * 100).round(1).to_string())

Path("output").mkdir(exist_ok=True)
ax = real.plot(figsize=(10, 5), marker="o", markersize=3)
ax.set_title("Mean declared income per taxpayer, constant 2024 euros")
ax.set_ylabel("Euros (2024 prices)")
ax.set_xlabel("Tax year\nSource: MEF, IRPEF by municipality; ISTAT, FOI index")
plt.tight_layout()
plt.savefig("output/real_income.png", dpi=150)
print("\nChart saved to output/real_income.png")

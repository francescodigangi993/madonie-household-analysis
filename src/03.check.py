"""Mean declared income (nominal): Madonie against the rest of Sicily."""
import sqlite3

import pandas as pd

# Total income is published only for 2023-2024, so rebuild it from the brackets.
BRACKETS = [
    "da 0 a 10000", "da 10000 a 15000", "da 15000 a 26000", "da 26000 a 55000",
    "da 55000 a 75000", "da 75000 a 120000", "oltre 120000",
]

with sqlite3.connect("data/madonie.db") as con:
    data = pd.read_sql("SELECT * FROM irpef", con)

amounts = [f"Reddito complessivo {b} euro - Ammontare in euro" for b in BRACKETS]
counts = [f"Reddito complessivo {b} euro - Frequenza" for b in BRACKETS]
data["amount"] = data[amounts].sum(axis=1)
data["count"] = data[counts].sum(axis=1)
data["area"] = data["is_madonie"].map({1: "Madonie", 0: "Rest of Sicily"})

totals = data.groupby(["Anno di imposta", "area"])[["amount", "count"]].sum()
table = (totals["amount"] / totals["count"]).unstack().round()
table["gap_%"] = ((table["Madonie"] / table["Rest of Sicily"] - 1) * 100).round(1)
print(table.to_string())

# Validation: compare the rebuilt total with the official one where it exists.
official = "Reddito complessivo - Ammontare in euro"
known = data.dropna(subset=[official])
ratio = known.groupby("Anno di imposta")["amount"].sum() / known.groupby("Anno di imposta")[official].sum()
print("\nRebuilt / official total:")
print(ratio.round(4).to_string())

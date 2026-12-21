"""Load the 2024 IRPEF file and keep the 15 Madonie Park municipalities."""
import unicodedata

import pandas as pd

PATH = "data/raw/irpef_2024.csv"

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


def load(path: str = PATH) -> pd.DataFrame:
    df = pd.read_csv(
        path,
        sep=";",
        dtype={"Codice Istat Comune": str, "Codice Istat Regione": str},
    )
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]

    wanted = {normalise(m) for m in MUNICIPALITIES}
    names = df["Denominazione Comune"].fillna("").map(normalise)
    result = df[names.isin(wanted) & (df["Sigla Provincia"] == "PA")].copy()

    missing = wanted - set(result["Denominazione Comune"].map(normalise))
    if missing:
        raise ValueError(f"Municipalities not found: {sorted(missing)}")

    result["mean_income"] = (
        result["Reddito complessivo - Ammontare in euro"]
        / result["Reddito complessivo - Frequenza"]
    )
    return result


if __name__ == "__main__":
    data = load()
    columns = ["Denominazione Comune", "Numero contribuenti", "mean_income"]
    print(data[columns].sort_values("mean_income", ascending=False).to_string(index=False))

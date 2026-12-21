# Madonie Household Analysis

Socio-economic conditions of households in the 15 municipalities of the Madonie Park (Sicily), from 1991 to today.

**Status:** work in progress. No results yet.

## Research question

Since 1991, have households in the Madonie moved closer to or further from the rest of Sicily in terms of employment, education, income and household composition?

## Area of study

Caltavuturo, Castelbuono, Castellana Sicula, Cefalù, Collesano, Geraci Siculo, Gratteri, Isnello, Petralia Soprana, Petralia Sottana, Polizzi Generosa, Pollina, San Mauro Castelverde, Scillato, Sclafani Bagni.

Comparison groups: the rest of the province of Palermo (excluding the city of Palermo) and Sicily.

## Data sources

| Source | Content | Coverage |
|---|---|---|
| ISTAT census, by census section | Population, households, education, work, housing | 1991, 2001, 2011, 2021, 2023 |
| MEF, Department of Finance | Personal income tax (IRPEF) by municipality | Annual, years to be confirmed |
| demo.istat.it | Population, births, deaths, migration | Annual, years to be confirmed |

## Method

1. Load and clean the raw files.
2. Harmonise municipality codes and variable definitions across years.
3. Adjust incomes for inflation.
4. Compare trends and convergence, with and without Cefalù.

## Limitations

- The park covers only part of each municipality, while the data refer to whole municipalities.
- Tax data describe taxpayers, not households.
- The census methodology changed after 2011, so comparisons across that break need caution.
- Fifteen municipalities are enough to describe and compare, not to support complex models.

## How to run

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/load_irpef.py
```

Raw data is not included in the repository. Download it from the sources above and put it in `data/raw/`. The IRPEF script expects `data/raw/irpef_2024.csv`.

# Madonie Household Analysis

Socio-economic conditions of the 15 municipalities of the Madonie Park (Sicily), with public data from MEF and ISTAT.

**Status:** work in progress. Income (2000-2024) and population (2002-2019) are analysed; census data (households, education, work) are not yet loaded.

## Research question

Since 1991, have households in the Madonie moved closer to or further from the rest of Sicily in terms of employment, education, income and household composition?

So far only the income and demography parts have answers, and they describe **taxpayers and residents, not households**.

## Main findings

**The income gap has narrowed.** Mean declared income per taxpayer went from 17.8% below the rest of Sicily (2000) to 7.3% below (2024). Without Cefalù: from -24.2% to -14.9%. In 2024 euros it grew by 28.7% in the Madonie and 14.0% in the rest of Sicily.

**The comparison group matters.** Against the rest of the province of Palermo (without the city of Palermo), the gap was already small: -3.0% in 2000, +1.5% in 2024 (without Cefalù: -10.5% and -6.9%).

**Every municipality narrowed the gap** with the rest of Sicily. In 2024 only Cefalù and Petralia Sottana are above its mean; San Mauro Castelverde is the furthest below (-30.1%).

**Employee income and pensions explain about two thirds of the change** (7.0 of 10.6 points):

| Source | Madonie (points) | Without Cefalù (points) |
|---|---|---|
| Employee income | 3.6 | 4.3 |
| Pensions | 3.4 | 3.2 |
| Property | 1.3 | 1.0 |
| Business and partnerships | 1.0 | 1.5 |
| Self-employment | 0.3 | 0.6 |
| Residual | 1.0 | -1.1 |
| **Total** | **10.6** | **9.4** |

**Low incomes are less frequent than before.** The share of taxpayers declaring under 10,000 euros fell from 68.6% to 30.8% in the Madonie and from 58.1% to 32.0% in the rest of Sicily. Limits are nominal, so part of the fall is inflation: the comparison between areas is more informative than the fall itself. High incomes remain rarer in the Madonie (over 55,000 euros: 2.8% against 3.9% in 2024), and inequality is lower (Gini lower bound 0.400 against 0.426).

**The area is losing residents and ageing** (2002-2019):

| | Madonie | Without Cefalù | Rest of province* |
|---|---|---|---|
| Residents | -10.9% | -14.9% | +0.2% |
| Aged 65+ | 23.8% → 27.4% | 25.0% → 28.0% | 15.6% → 20.4% |
| Under 15 | 14.0% → 10.7% | 14.0% → 10.5% | 17.8% → 14.6% |

\* Includes the city of Palermo, so it is not the group used for the income comparison above.

Taxpayers fell by 10.9% over the same years. The fall in residents aged 15+ (or 20+) accounts for roughly 55-68% of it.

**What these results do not show:** that households are better off. Those who left may differ from those who stayed, and a household can have several taxpayers or none.

A longer discussion of the income results is in [docs/income_conclusions.md](docs/income_conclusions.md).

## Area of study

Caltavuturo, Castelbuono, Castellana Sicula, Cefalù, Collesano, Geraci Siculo, Gratteri, Isnello, Petralia Soprana, Petralia Sottana, Polizzi Generosa, Pollina, San Mauro Castelverde, Scillato, Sclafani Bagni.

## Data sources

| Source | Content | Used so far |
|---|---|---|
| [MEF, Department of Finance](https://www.finanze.gov.it/) | Personal income tax (IRPEF) returns by municipality | Tax years 2000-2024 |
| [ISTAT, demo.istat.it](https://demo.istat.it/) | Resident population by age and sex, reconstruction | 2002-2019, 15 municipalities and province of Palermo |
| [ISTAT, value of money in Italy](https://www.istat.it/wp-content/uploads/2025/04/Nota_informativa_valore_moneta_2024.pdf) | FOI price index without tobacco | Base year 2024 |
| ISTAT census, by census section | Population, households, education, work, housing | Not yet loaded |

## Method

- Total income is published only for 2023-2024. For all years it is rebuilt from the seven positive income brackets; where the official total exists, the rebuilt one is 98-99% of it.
- Column names that change between years are mapped to one name.
- Every comparison is shown with and without Cefalù.
- The decomposition writes mean income as the sum, over sources, of (share of taxpayers with that source × mean amount), plus a residual. Share and amount effects are split symmetrically. It is an accounting exercise, not a causal one.
- The Gini index is computed from bracket totals, ignoring inequality inside each bracket, so it is a lower bound.

## Data notes

- Employee income, 2000-2001: the separate "employee and pension" column is added to employee income. This makes the series consistent with 2002, but the MEF definition has not been verified. Starting the decomposition in 2002 gives a change of 9.1 points, with the same two main sources.
- Employee income, 2007: excluded from the yearly series. The share of taxpayers drops for one year only (Madonie 40.8% in 2006, 29.7% in 2007, 43.5% in 2008). The break is in the source file; its cause is unknown.
- Taxable income is distorted in 2003-2006 by the "no tax area" deduction, so it is used only as a check.
- Empty cells in the brackets are more frequent in the Madonie; the rebuilt total understates the Madonie by about half a point more than the rest of Sicily (checked for 2023-2024). Figures for the smallest municipalities are less reliable.

## Limitations

- Tax data describe taxpayers, not households.
- Changes in tax rules over 25 years can move income in or out of the published columns. MEF total income includes rents under the flat tax (cedolare secca) but excludes income under the flat-rate regimes for the self-employed; the effect on the gap is unknown.
- Constant euros use a national price index, which ignores price differences between areas.
- The park covers only part of each municipality, while the data refer to whole municipalities.
- Municipalities are matched by name; codes and boundaries have not been checked.
- Fifteen municipalities are enough to describe and compare, not to support complex models.

## How to run

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/01.load_all_irpef.py   # builds data/madonie.db (run first)
python src/02.check_raw.py
python src/03.check.py
python src/04.robustness.py
python src/05.composition.py
python src/06.real_income.py
python src/07.municipalities.py
python src/08.demography.py
python src/09.decomposition.py
python src/10.distribution.py
```

Raw data is not included in the repository. Put the yearly IRPEF files (CSV or zip) in `data/raw/` and the population files in `data/demo/`, keeping their original names. Charts are written to `output/`.

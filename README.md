# Nigerian Ports: Visible Traffic, Invisible Emissions

Marine Engineer | Front-End Developer | Data Analyst
Abiodun Emmanuel Bambe. Portfolio: https://abbeycoder.github.io/
LinkedIn: https://www.linkedin.com/in/abiodun-bambe

## The question
Nigeria can count its ships. Can it count their emissions? This project
measures how port traffic spread across 29 Nigerian ports and terminals
from 2019 to 2025, and names the emissions data Nigeria does not yet
publish.

## Headline results (real data, IMF PortWatch)

| Measure | 2019 | 2025 |
|---|---:|---:|
| Total recorded port calls | 4,380 | 4,526 |
| Lagos share of calls | 50.9% | 43.2% |
| Lagos plus Lekki share | 51.9% | 49.0% |
| Tanker share of calls | 54.0% | 45.1% |
| Container share of calls | 20.1% | 25.1% |

- Monthly trend: Lagos share fell by about 1.23 percentage points per
  year, honest range 0.89 to 1.58, surviving six uncertainty checks
  (Table 4).
- Onne gained 199 calls between 2019 and 2025, so the spread is not
  only Lekki. Lagos was already falling before Lekki commercial
  operations began in April 2023, so this project does not claim Lekki
  caused the fall.
- Offshore Oil Terminal 4 jumped by 251 calls, from 8 to 259. That is
  flagged openly as a possible AIS detection artefact, not hidden, and
  the result still points down when that terminal is removed.

![Concentration trend, 2019 to 2025](figures/fig1_concentration.png)
![Biggest gainers and losers, 2019 to 2025](figures/fig2_decomposition.png)
![Vessel mix change, 2019 to 2025](figures/fig3_vessel_mix.png)
![Monthly shares and uncertainty checks](figures/fig4_uncertainty_checks.png)

## What is in this repo
- `scripts/` Python analysis (pandas, NumPy, SciPy, Matplotlib).
- `results/` Tables 1 to 6 as CSV, open in Excel to check. Table 1b is
  the named ports only check, with offshore terminals excluded.
- `figures/` Figures 1 to 4 as PNG.
- `data/` Source manifest and download notes. The source file itself is
  not redistributed here, see `data/README.md`.

## Reproduce it
1. `pip install -r requirements.txt`
2. Put the monthly source file at `data/nigeria_portwatch_monthly.csv`,
   or point `PORTWATCH_CSV` at your local copy. See `data/README.md`.
3. `python scripts/analysis_step1.py`
4. `python scripts/analysis_step2_uncertainty.py`

Both scripts check that the panel is 29 ports by 84 months (2019 to
2025) before they calculate anything, and write back into `results/`
and `figures/`.

## Sources and limits
IMF PortWatch monthly port activity, 29 Nigerian ports and terminals,
2019 to 2025. Sources: Kpler; UN Global Platform; IMF PortWatch
(portwatch.imf.org). Port calls measure arrivals, not cargo tonnes or
emissions. No public Nigerian ship fuel or emissions register was
found; that gap is the second half of the study. Companion project:
Voyage Fuel and Emissions Log,
https://github.com/AbbeyCoder/voyage-fuel-emissions-log

## Status
Working research project, December 2026. Journal paper in preparation.
Nothing here claims a result the data cannot carry.

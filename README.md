# Nassau Candy: Product Line Profitability & Margin Performance Analysis

An interactive Streamlit dashboard that shows which products, divisions and factories drive Nassau Candy Distributor's profit, where margins are weak, and what actions to take.

[**Live dashboard**](https://candy-margin-insights.streamlit.app/) · [**Source code**](https://github.com/undilahari-ai/nassau_candy)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.52%2B-FF4B4B?logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?logo=pandas&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-20%20passing-brightgreen?logo=pytest&logoColor=white)

[![Dashboard preview](docs/screenshots/dashboard_overview.webp)](https://candy-margin-insights.streamlit.app/)

## Overview

High sales do not always mean high profit. This project analyses 10,194 order lines (January 2024 to December 2025; 15 products, 3 divisions, 5 factories) to help decide what to protect, reprice or review.

## Key results

313 exact repeat lines are removed by default.

| KPI | Result |
| --- | ---: |
| Total sales | $138,284 |
| Gross profit | $91,076 |
| Gross margin | 65.9% |
| Units sold | 37,667 |
| Orders | 5,067 |
| Sales growth, 2025 vs 2024 | +44% |

- **Profit is concentrated.** Five Wonka Bar products earn about 95% of gross profit, and five products make 80% of it.
- **Chocolate leads,** with about 93% of sales and 95% of profit.
- **Kazookles is the margin risk:** a 7.7% margin, or $0.25 profit per unit.
- **Eight small products** each earn under 0.5% of sales and profit, so they are candidates for review.
- **Sales are seasonal.** September to December brings about 52% of yearly sales.

## Dashboard features

- Filters for date range, division, product and margin threshold.
- Option to include or exclude repeat lines.
- KPI cards and business insights that update with the filters.
- Product profitability and margin analysis.
- Division, region and factory performance, with a factory map.
- Profit concentration (Pareto) analysis.
- One recommended action per product: Protect, Maintain, Reprice / renegotiate, or Discontinuation review.
- CSV download.

## Data preparation

- 10,194 original order lines, covering January 2024 to December 2025.
- Corrected the product label and set divisions from the Product ID prefix.
- Flagged 313 exact repeat lines and excluded them by default.
- Calculated gross profit, gross margin and profit per unit.
- Counted orders as one customer on one day.

## Methodology

1. Load and clean the data.
2. Explore the data.
3. Calculate gross profit and margin.
4. Analyse products, divisions and factories.
5. Measure profit concentration.
6. Flag low-margin and low-contribution products.
7. Recommend an action for each product.

## Technology

Python · Streamlit · Pandas · NumPy · Plotly · Pytest · Git and GitHub · Streamlit Community Cloud

## Run locally

```bash
git clone https://github.com/undilahari-ai/nassau_candy.git
cd nassau_candy
python -m venv .venv
```

Activate the environment:

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate
```

Install and run:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501. The factory map needs an internet connection.

Run the tests:

```bash
python -m pytest -q
```

## Project structure

```text
nassau_candy/
├── app.py
├── requirements.txt
├── data/
│   └── Nassau Candy Distributor.csv
├── src/
│   ├── analytics.py
│   ├── load_data.py
│   └── theme.py
├── tests/
│   └── test_analytics.py
└── docs/
    └── screenshots/
        ├── dashboard_overview.webp
        ├── 2_division.png
        ├── 3_cost_risk.png
        ├── 4_concentration.png
        ├── 5_factories.png
        ├── 6_actions.png
        └── 7_data_notes.png
```

## Limitations

- Prices and costs are fixed for the whole period.
- Some repeat lines may be genuine repeat purchases.
- Shipping dates are placeholders and shipping costs are unavailable.
- Some products have small samples.
- Seasonality is based on two years of data.

## Documentation

- [Research paper and executive summary](https://drive.google.com/file/d/1Co9IRqVnC3IV-UJgdahXdFdojoejBwE7/view?usp=sharing)

## Author

**Undi Lahari**, BCA, B.V. Raju College, Bhimavaram
[GitHub](https://github.com/undilahari-ai) · [Live dashboard](https://candy-margin-insights.streamlit.app/)

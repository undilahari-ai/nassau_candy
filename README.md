# Nassau Candy: Product Line Profitability and Margin Performance

An interactive Streamlit dashboard that shows which products, divisions and factories make money,
which ones are margin risks, and what to do about each one.

![Product overview](docs/screenshots/1_product_overview.png)

## Headline findings (all data, repeat lines removed)

- Sales **$138,284**, gross profit **$91,076**, gross margin **65.9%**, 37,667 units, 5,067 orders.
- **5 Wonka Bars make 95% of profit.** Chocolate is 93% of sales; Sugar (6 products) is 0.3%.
- **5 of 15 products make 80% of profit.** 9 products each earn under 0.5% of profit.
- **Kazookles is the one real margin risk**: 7.7% margin, $0.25 profit per unit.
- **Lot's O' Nuts and Wicked Choccy's make 95% of profit.** The Other Factory has a 12% margin.
- Sales grew **44% in 2025**. Sep to Dec bring 52% of yearly sales.

Full write-up: [`docs/Research_Paper.docx`](docs/Research_Paper.docx) and
[`docs/Executive_Summary.docx`](docs/Executive_Summary.docx) (same text as the `.md` files beside them).

## Run it

1. Install Python 3.10 or newer.
2. `pip install -r requirements.txt` (needs **Streamlit 1.52 or newer**)
3. `streamlit run app.py`, then open http://localhost:8501
4. Tests: `python -m pytest -q` (20 tests)

The factory map loads its base map from the internet; everything else works offline.

## Filters (left sidebar)

| Filter | What it does |
|---|---|
| Remove exact repeat lines | Drops 313 rows that are identical to another row except Row ID. On by default |
| Order date range | Limits every chart and number to those dates. Pick both dates; it waits for the second |
| Division | Show one or more divisions |
| Margin risk threshold | Products below this margin are flagged red and get a "Reprice" action |
| Find a product | Filters the table and fades other products in the profit bars and the cost-vs-sales scatter |

KPI cards show the change against the previous period of the same length when the data goes back that far.

## Tabs

1. **Product overview**: profit leaderboard, revenue vs profit share, margin table with action, monthly and year-on-year trend
2. **Division performance**: sales vs profit, weighted vs simple margin, margin spread, regions
3. **Cost & risk**: cost vs sales scatter, margin risk flags, cost share, margin stability
4. **Profit concentration**: Pareto (80/20) charts, top states, customer dependence
5. **Factories**: profit and margin by factory, factory map
6. **Actions**: Protect, Maintain, Reprice / renegotiate cost, or Discontinuation review for every product
7. **Data notes**: data findings and every formula used

## Data cleaning (what changed and why)

| Step | Detail |
|---|---|
| Labels | "Wonka Bar -Scrumdiddlyumptious" had a missing space and is corrected |
| Division | Division follows the Product ID prefix. Fizzy Lifting Drinks moves from Sugar to Other (code OTH, and the brief lists it under Other) |
| Repeat lines | 313 rows (2.5% of sales, all Chocolate) are identical to another row except Row ID. Removed by default, can be kept |
| Orders | Order ID is country + year + customer + product, so it is not an order. One customer on one day = one order (5,067) |
| Invalid rows | Rows with zero or negative sales or units would be dropped (none found) |
| Missing values | None. Gross profit = sales - cost on every row |
| Ship dates | 2.5 to 4.5 years after the order date, so they are placeholders. Shipping speed and routes are not analysed |
| Factory | Added from the product-to-factory table in the project brief |

## Action rules

| Action | Rule |
|---|---|
| Reprice / renegotiate cost | Margin below the slider value and at least 0.5% of revenue |
| Discontinuation review | Under 0.5% of profit and under 0.5% of revenue |
| Protect | At least 5% of profit and margin above the slider value |
| Maintain | Everything else |

## Project layout

```
app.py                  Streamlit app (tabs, filters, charts)
src/load_data.py        cleaning, factory mapping, cleaning report
src/analytics.py        KPIs, summaries, Pareto, actions, computed insights
src/theme.py            colours and styling
tests/test_analytics.py 20 tests
data/                   source CSV
docs/                   research paper, executive summary, screenshots
```

## Known limits

- Each product has one price and one unit cost for the whole period, so product margins never change over time. Margin volatility is zero for the products that can be measured.
- The 313 repeat lines may be real repeat purchases; the sidebar box lets you keep them.
- No shipping cost or usable ship dates, so route efficiency cannot be measured.

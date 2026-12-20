import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.analytics import (ACTION_MAINTAIN, ACTION_PROTECT, ACTION_REPRICE, ACTION_REVIEW,  # noqa: E402
                           classify_action, division_summary, factory_summary, headline_kpis,
                           kpi_deltas, pareto, product_summary, region_summary, write_insights,
                           year_over_year)
from src.load_data import cleaning_report, load_data  # noqa: E402

df = load_data()
df_all = load_data(drop_repeats=False)
report = cleaning_report()


# ---------------------------------------------------------------- cleaning
def test_raw_row_count_is_kept_when_repeats_are_not_dropped():
    assert len(df_all) == 10194 == report["raw_rows"]


def test_repeat_lines_are_found_and_removed_by_default():
    assert report["repeat_lines"] == 313
    assert len(df) == 10194 - 313
    assert not df.drop(columns=["Row ID"]).duplicated().any()


def test_no_missing_values_in_core_columns():
    assert df[["Sales", "Cost", "Gross Profit", "Units"]].notna().all().all()


def test_gross_profit_equals_sales_minus_cost():
    assert ((df["Sales"] - df["Cost"] - df["Gross Profit"]).abs() < 0.011).all()


def test_product_name_harmonised():
    assert "Wonka Bar - Scrumdiddlyumptious" in set(df["Product Name"])
    assert "Wonka Bar -Scrumdiddlyumptious" not in set(df["Product Name"])


def test_fizzy_lifting_drinks_is_in_other():
    assert set(df.loc[df["Product"] == "Fizzy Lifting Drinks", "Division"]) == {"Other"}
    assert report["fizzy_raw_division"] == "Sugar"  # what the CSV said before cleaning


def test_every_product_has_a_factory_and_division_matches_id():
    assert df["Factory"].notna().all()
    prefix = df["Product ID"].str[:3].map({"CHO": "Chocolate", "OTH": "Other", "SUG": "Sugar"})
    assert (prefix == df["Division"]).all()


def test_orders_are_customer_days_not_order_ids():
    k = headline_kpis(df)
    assert k["Orders"] == df.groupby(["Customer ID", "Order Date"]).ngroups == 5067
    assert k["Orders"] < df["Order ID"].nunique()


def test_dates_parsed():
    assert pd.api.types.is_datetime64_any_dtype(df["Order Date"])
    assert df["Order Date"].min().year == 2024


# ---------------------------------------------------------------- KPIs
def test_margin_between_0_and_100():
    assert product_summary(df)["Margin %"].between(0, 100).all()


def test_margin_formula():
    k = headline_kpis(df)
    assert abs(k["Margin %"] - (df["Gross Profit"].sum() / df["Sales"].sum() * 100)) < 1e-9


def test_product_totals_match_overall():
    p = product_summary(df)
    assert abs(p["Gross Profit"].sum() - df["Gross Profit"].sum()) < 1e-6
    assert abs(p["Profit Share %"].sum() - 100) < 1e-6


def test_division_region_factory_totals():
    for fn in (division_summary, region_summary, factory_summary):
        assert abs(fn(df)["Sales"].sum() - df["Sales"].sum()) < 1e-6


def test_factory_profit_shares_sum_to_100():
    assert abs(factory_summary(df)["Profit Share %"].sum() - 100) < 1e-6
    assert len(factory_summary(df)) == 5


def test_pareto_cumulative_reaches_100():
    p, n = pareto(product_summary(df), "Gross Profit")
    assert abs(p["Cumulative %"].iloc[-1] - 100) < 1e-9
    assert 1 <= n <= len(p)
    assert p["Cumulative %"].iloc[n - 1] >= 80


def test_kpi_deltas():
    d = kpi_deltas({"Sales": 150, "Gross Profit": 90, "Profit per Unit": 2, "Units": 100, "Orders": 50, "Margin %": 60},
                   {"Sales": 100, "Gross Profit": 60, "Profit per Unit": 2, "Units": 100, "Orders": 50, "Margin %": 58})
    assert abs(d["Sales"] - 50) < 1e-9 and abs(d["Margin %"] - 2) < 1e-9
    assert kpi_deltas({"Sales": 1}, None) == {}


def test_year_over_year_has_a_column_per_year():
    y = year_over_year(df)
    assert {2024, 2025} <= set(y.columns) and len(y) == 12


# ---------------------------------------------------------------- actions
def test_action_rules():
    assert classify_action(8, 0.1, 0.9) == ACTION_REPRICE        # low margin, real sales
    assert classify_action(60, 0.05, 0.05) == ACTION_REVIEW      # tiny everything
    assert classify_action(66, 20, 19) == ACTION_PROTECT         # core earner
    assert classify_action(50, 4, 5.7) == ACTION_MAINTAIN        # in between


def test_actions_on_real_data():
    p = product_summary(df).set_index("Product")
    assert p.loc["Kazookles", "Action"] == ACTION_REPRICE
    assert p.loc["Scrumdiddlyumptious", "Action"] == ACTION_PROTECT
    assert p.loc["Lickable Wallpaper", "Action"] == ACTION_MAINTAIN
    assert (p["Action"] == ACTION_PROTECT).sum() == 5


def test_insights_are_computed_not_fixed():
    p = product_summary(df)
    k = headline_kpis(df)
    low = " ".join(h for _, h in write_insights(p, k, 20))
    none = " ".join(h for _, h in write_insights(p, k, 0))
    assert "Kazookles" in low and "Kazookles" not in none

"""KPI and analysis functions. Everything here is pure pandas (easy to test)."""
import numpy as np
import pandas as pd

LOW_MARGIN_DEFAULT = 20.0  # % - below this a product is flagged "high risk"
HEALTHY_MARGIN = 40.0      # % - above this a product is "healthy"
CORE_SHARE = 5.0           # % of profit - at or above: "Core earner"
MARGINAL_SHARE = 0.5       # % of profit/sales - below: "Marginal"

ACTION_PROTECT = "Protect"
ACTION_MAINTAIN = "Maintain"
ACTION_REPRICE = "Reprice / renegotiate cost"
ACTION_REVIEW = "Discontinuation review"


def _add_shares_and_margin(g: pd.DataFrame, total_sales: float, total_gp: float) -> pd.DataFrame:
    g["Margin %"] = np.where(g["Sales"] > 0, g["Gross Profit"] / g["Sales"] * 100, np.nan)
    g["Profit per Unit"] = np.where(g["Units"] > 0, g["Gross Profit"] / g["Units"], np.nan)
    g["Revenue Share %"] = g["Sales"] / total_sales * 100 if total_sales else 0
    g["Profit Share %"] = g["Gross Profit"] / total_gp * 100 if total_gp else 0
    return g


def headline_kpis(df: pd.DataFrame) -> dict:
    sales, gp, cost, units = (df[c].sum() for c in ["Sales", "Gross Profit", "Cost", "Units"])
    orders = df["Order Key"].nunique() if "Order Key" in df else df["Order ID"].nunique()
    return {
        "Sales": sales,
        "Gross Profit": gp,
        "Cost": cost,
        "Units": units,
        "Margin %": gp / sales * 100 if sales else 0.0,
        "Profit per Unit": gp / units if units else 0.0,
        "Orders": orders,
    }


def kpi_deltas(cur: dict, prior: dict | None) -> dict:
    """Change vs a prior period. Margin change is in points, the rest in %. None if no prior."""
    if not prior or not prior.get("Sales"):
        return {}
    out = {}
    for k in ["Sales", "Gross Profit", "Profit per Unit", "Units", "Orders"]:
        out[k] = (cur[k] / prior[k] - 1) * 100 if prior[k] else None
    out["Margin %"] = cur["Margin %"] - prior["Margin %"]
    return out


def classify_action(margin: float, profit_share: float, revenue_share: float,
                    low_margin: float = LOW_MARGIN_DEFAULT) -> str:
    """Rule that turns a product's numbers into a decision the business can act on.

    - Reprice / renegotiate cost: margin below the risk line and the product still has real sales
      (at least 0.5% of revenue), so fixing the margin is worth the effort.
    - Discontinuation review: the product earns under 0.5% of profit and has under 0.5% of revenue,
      so it adds range complexity for almost no return.
    - Protect: core earner (5%+ of profit) with a margin above the risk line.
    - Maintain: everything else.
    """
    if margin < low_margin and revenue_share >= MARGINAL_SHARE:
        return ACTION_REPRICE
    if profit_share < MARGINAL_SHARE and revenue_share < MARGINAL_SHARE:
        return ACTION_REVIEW
    if profit_share >= CORE_SHARE and margin >= low_margin:
        return ACTION_PROTECT
    return ACTION_MAINTAIN


def product_summary(df: pd.DataFrame, low_margin: float = LOW_MARGIN_DEFAULT) -> pd.DataFrame:
    g = (
        df.groupby(["Product", "Product Name", "Division"], as_index=False)
        .agg(Sales=("Sales", "sum"), Cost=("Cost", "sum"),
             **{"Gross Profit": ("Gross Profit", "sum")}, Units=("Units", "sum"),
             Orders=("Order Key", "nunique"))
    )
    g = _add_shares_and_margin(g, df["Sales"].sum(), df["Gross Profit"].sum())
    g["Risk Segment"] = np.select(
        [g["Margin %"] < low_margin, g["Margin %"] < max(low_margin, HEALTHY_MARGIN)],
        ["High risk", "Moderate"], default="Healthy")
    g["Role"] = np.select(
        [g["Profit Share %"] >= CORE_SHARE, g["Profit Share %"] >= MARGINAL_SHARE],
        ["Core earner", "Supporting"], default="Marginal")
    g["Action"] = [classify_action(m, p, r, low_margin) for m, p, r in
                   zip(g["Margin %"], g["Profit Share %"], g["Revenue Share %"])]
    g["Margin Rank"] = g["Margin %"].rank(ascending=False, method="min").astype(int)
    g["Profit Rank"] = g["Gross Profit"].rank(ascending=False, method="min").astype(int)
    return g.sort_values("Gross Profit", ascending=False).reset_index(drop=True)


def division_summary(df: pd.DataFrame) -> pd.DataFrame:
    g = (
        df.groupby("Division", as_index=False)
        .agg(Sales=("Sales", "sum"), Cost=("Cost", "sum"),
             **{"Gross Profit": ("Gross Profit", "sum")}, Units=("Units", "sum"),
             Products=("Product", "nunique"))
    )
    g = _add_shares_and_margin(g, df["Sales"].sum(), df["Gross Profit"].sum())
    prod = product_summary(df)
    simple = prod.groupby("Division")["Margin %"].mean().rename("Simple Avg Margin %")
    g = g.merge(simple, on="Division", how="left")
    g = g.rename(columns={"Margin %": "Weighted Margin %"})
    g["Profit minus Revenue Share (pts)"] = g["Profit Share %"] - g["Revenue Share %"]
    return g.sort_values("Gross Profit", ascending=False).reset_index(drop=True)


def region_summary(df: pd.DataFrame) -> pd.DataFrame:
    g = (
        df.groupby("Region", as_index=False)
        .agg(Sales=("Sales", "sum"), Cost=("Cost", "sum"),
             **{"Gross Profit": ("Gross Profit", "sum")}, Units=("Units", "sum"))
    )
    g = _add_shares_and_margin(g, df["Sales"].sum(), df["Gross Profit"].sum())
    return g.sort_values("Gross Profit", ascending=False).reset_index(drop=True)


def factory_summary(df: pd.DataFrame) -> pd.DataFrame:
    g = (
        df.groupby("Factory", as_index=False)
        .agg(Sales=("Sales", "sum"), Cost=("Cost", "sum"),
             **{"Gross Profit": ("Gross Profit", "sum")}, Units=("Units", "sum"),
             Products=("Product", "nunique"))
    )
    g = _add_shares_and_margin(g, df["Sales"].sum(), df["Gross Profit"].sum())
    return g.sort_values("Gross Profit", ascending=False).reset_index(drop=True)


def state_summary(df: pd.DataFrame) -> pd.DataFrame:
    g = (
        df.groupby("State/Province", as_index=False)
        .agg(Sales=("Sales", "sum"), **{"Gross Profit": ("Gross Profit", "sum")})
    )
    g["Margin %"] = g["Gross Profit"] / g["Sales"] * 100
    return g.sort_values("Sales", ascending=False).reset_index(drop=True)


def monthly_margin(df: pd.DataFrame, by: str = "Product") -> pd.DataFrame:
    g = df.groupby([by, "Order Month"], as_index=False).agg(
        Sales=("Sales", "sum"), **{"Gross Profit": ("Gross Profit", "sum")})
    g["Margin %"] = g["Gross Profit"] / g["Sales"] * 100
    return g


def year_over_year(df: pd.DataFrame, value: str = "Sales") -> pd.DataFrame:
    """Calendar-month totals with one column per year (for a year-on-year line chart)."""
    t = df.assign(Month=df["Order Date"].dt.month, Year=df["Order Date"].dt.year)
    return t.pivot_table(index="Month", columns="Year", values=value, aggfunc="sum").reset_index()


def margin_volatility(df: pd.DataFrame, by: str = "Product", min_months: int = 6,
                      min_sales_per_month: float = 25.0) -> pd.DataFrame:
    """Std-dev and coefficient of variation of monthly margin.

    Months with very small sales are skipped because a handful of orders makes the
    margin jump around for reasons that have nothing to do with pricing.
    """
    m = monthly_margin(df, by)
    m = m[m["Sales"] >= min_sales_per_month]
    out = m.groupby(by)["Margin %"].agg(["mean", "std", "count"]).reset_index()
    out.columns = [by, "Avg Monthly Margin %", "Std Dev (pts)", "Months"]
    out["CV"] = out["Std Dev (pts)"] / out["Avg Monthly Margin %"]
    out = out[out["Months"] >= min_months]
    return out.sort_values("CV", ascending=False).reset_index(drop=True)


def pareto(summary: pd.DataFrame, value: str, threshold: float = 80.0) -> tuple[pd.DataFrame, int]:
    """Sort by `value`, add cumulative %, return (table, #items needed to reach threshold)."""
    p = summary.sort_values(value, ascending=False).reset_index(drop=True).copy()
    total = p[value].sum()
    p["Cumulative %"] = p[value].cumsum() / total * 100 if total else 0
    p["Rank"] = np.arange(1, len(p) + 1)
    n = int((p["Cumulative %"] < threshold).sum() + 1) if len(p) else 0
    return p, min(n, len(p))


def flag_outliers(summary: pd.DataFrame, z: float = 2.0) -> pd.DataFrame:
    s = summary.copy()
    sd = s["Margin %"].std()
    s["Margin Z-score"] = (s["Margin %"] - s["Margin %"].mean()) / sd if sd else 0
    s["Margin Outlier"] = s["Margin Z-score"].abs() >= z
    return s


def top_customers(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    g = (df.groupby("Customer ID", as_index=False)
         .agg(Sales=("Sales", "sum"), **{"Gross Profit": ("Gross Profit", "sum")}))
    g["Profit Share %"] = g["Gross Profit"] / g["Gross Profit"].sum() * 100
    return g.sort_values("Gross Profit", ascending=False).head(n).reset_index(drop=True)


def write_insights(prod: pd.DataFrame, kpis: dict, threshold: float) -> list[tuple[str, str]]:
    """Plain-language findings computed from the current selection: [(tone, html), ...]."""
    out: list[tuple[str, str]] = []
    if prod.empty:
        return out
    top = prod.iloc[0]
    out.append(("good", f"<b>{top['Product']}</b> is the biggest profit earner: ${top['Gross Profit']:,.0f} "
                        f"({top['Profit Share %']:.1f}% of profit) at a {top['Margin %']:.1f}% margin."))
    p, n80 = pareto(prod, "Gross Profit")
    tiny = prod[prod["Profit Share %"] < MARGINAL_SHARE]
    conc = f"<b>{n80} of {len(prod)} products</b> make 80% of the profit."
    conc += (f" {len(tiny)} products each earn under {MARGINAL_SHARE}% and together add "
             f"{tiny['Profit Share %'].sum():.1f}%." if len(tiny) else "")
    out.append(("info", conc))
    risky = prod[prod["Margin %"] < threshold].sort_values("Sales", ascending=False)
    if len(risky):
        names = ", ".join(risky["Product"].head(3)) + (f" and {len(risky) - 3} more" if len(risky) > 3 else "")
        gain = (HEALTHY_MARGIN / 100 * risky["Sales"] - risky["Gross Profit"]).clip(lower=0).sum()
        out.append(("risk", f"<b>{len(risky)} product{"s" if len(risky) != 1 else ""} below {threshold:.0f}% margin:</b> {names}. "
                            f"Lifting {'it' if len(risky) == 1 else 'them'} to {HEALTHY_MARGIN:.0f}% would add about ${gain:,.0f} "
                            f"({gain / kpis['Gross Profit'] * 100:.1f}% of profit)."))
    else:
        out.append(("good", f"<b>No product is below {threshold:.0f}% margin</b> in this selection."))
    review = prod[prod["Action"] == ACTION_REVIEW]
    if len(review):
        out.append(("info", f"<b>{len(review)} products</b> are flagged for discontinuation review: each is under "
                            f"{MARGINAL_SHARE}% of both sales and profit."))
    return out

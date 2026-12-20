"""Nassau Candy - Product Line Profitability Dashboard (Streamlit)."""
import datetime as dt

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.analytics import (ACTION_MAINTAIN, ACTION_PROTECT, ACTION_REPRICE, ACTION_REVIEW,
                           CORE_SHARE, HEALTHY_MARGIN, LOW_MARGIN_DEFAULT, MARGINAL_SHARE,
                           division_summary, factory_summary, flag_outliers, headline_kpis,
                           kpi_deltas, margin_volatility, monthly_margin, pareto, product_summary,
                           region_summary, state_summary, top_customers, write_insights,
                           year_over_year)
from src.load_data import FACTORIES, cleaning_report, load_data
from src.theme import (CSS, CUMULATIVE, DIVISION_COLORS, MUTED, PROFIT_COLOR, RISK, SALES_COLOR,
                       money, pct, style_fig)

st.set_page_config(page_title="Nassau Candy | Profitability", page_icon=None, layout="wide")
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_data
def get_data(drop_repeats: bool) -> pd.DataFrame:
    return load_data(drop_repeats=drop_repeats)


@st.cache_data
def get_report() -> dict:
    return cleaning_report()


report = get_report()

# --------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown('<div class="brand">Nassau Candy</div>'
                '<div class="brand-sub">Product line profitability</div>', unsafe_allow_html=True)
    st.subheader("Filters")
    drop_repeats = st.checkbox(
        f"Remove {report['repeat_lines']} exact repeat lines", value=True,
        help="Lines identical to another line in every column except Row ID. They may be double "
             "entries. Untick to keep them.")
    full = get_data(drop_repeats)

    dmin, dmax = full["Order Date"].min().date(), full["Order Date"].max().date()
    picked = st.date_input("Order date range", value=(dmin, dmax), min_value=dmin, max_value=dmax)
    divisions = st.multiselect("Division", sorted(full["Division"].unique()),
                               default=sorted(full["Division"].unique()))
    threshold = st.slider("Margin risk threshold (%)", 0, 80, int(LOW_MARGIN_DEFAULT), step=5,
                          help="Products with a gross margin below this are flagged as margin risks.")
    search = st.text_input("Find a product", placeholder="e.g. Milk Chocolate").strip()

# A date range needs two dates. While only the first is picked, wait instead of resetting.
if not (isinstance(picked, (tuple, list)) and len(picked) == 2):
    st.info("Pick an end date in the sidebar to apply the date range.")
    st.stop()
start, end = picked

base = full[full["Division"].isin(divisions)]
df = base[(base["Order Date"].dt.date >= start) & (base["Order Date"].dt.date <= end)]

if df.empty:
    st.warning("No orders match these filters. Widen the date range or pick at least one division.")
    st.stop()

# Prior period of the same length, directly before the selected start (None if the data does not go back)
span = (end - start).days + 1
p_start, p_end = start - dt.timedelta(days=span), start - dt.timedelta(days=1)
prior_df = base[(base["Order Date"].dt.date >= p_start) & (base["Order Date"].dt.date <= p_end)]
has_prior = p_start >= dmin and not prior_df.empty

prod = product_summary(df, low_margin=threshold)
div = division_summary(df)
reg = region_summary(df)
k = headline_kpis(df)
deltas = kpi_deltas(k, headline_kpis(prior_df) if has_prior else None)
match = (prod["Product Name"].str.contains(search, case=False, regex=False)
         if search else pd.Series(True, index=prod.index))

# --------------------------------------------------------------------------- header + KPIs
st.markdown(
    f'<div class="hero"><h1>Product Line Profitability</h1>'
    f'<p>{start:%d %b %Y} to {end:%d %b %Y} &nbsp;|&nbsp; {len(prod)} products &nbsp;|&nbsp; '
    f'{k["Orders"]:,} orders (customer-days)</p></div>', unsafe_allow_html=True)


def kpi(col, label, value, key, as_points=False):
    d = deltas.get(key)
    text = None if d is None else (f"{d:+.1f} pts" if as_points else f"{d:+.1f}%")
    col.metric(label, value, text, border=True,
               help="Change vs the previous period of the same length." if has_prior else
               "No earlier period of the same length exists in the data.")


c = st.columns(5)
kpi(c[0], "Sales", money(k["Sales"]), "Sales")
kpi(c[1], "Gross profit", money(k["Gross Profit"]), "Gross Profit")
kpi(c[2], "Gross margin", pct(k["Margin %"]), "Margin %", as_points=True)
kpi(c[3], "Profit per unit", money(k["Profit per Unit"], 2), "Profit per Unit")
kpi(c[4], "Units sold", f"{int(k['Units']):,}", "Units")

# --------------------------------------------------------------------------- insights (computed)
st.write("")
insights = write_insights(prod, k, threshold)
for col, (tone, html) in zip(st.columns(len(insights)), insights):
    css = {"good": "insight good", "risk": "insight risk"}.get(tone, "insight")
    col.markdown(f'<div class="{css}">{html}</div>', unsafe_allow_html=True)

st.write("")
tab_prod, tab_div, tab_diag, tab_conc, tab_fact, tab_act, tab_notes = st.tabs(
    ["Product overview", "Division performance", "Cost & risk", "Profit concentration",
     "Factories", "Actions", "Data notes"])


def division_bars(frame, x, y, title, text=None, xtitle=None, hl=None):
    """Horizontal bars coloured by division. `hl` is a boolean Series for search highlighting."""
    fig = go.Figure()
    for d, sub in frame.groupby("Division"):
        opac = [1.0 if (hl is None or hl.loc[i]) else 0.25 for i in sub.index]
        fig.add_bar(x=sub[x], y=sub[y], orientation="h", name=d,
                    marker=dict(color=DIVISION_COLORS.get(d, MUTED), opacity=opac),
                    text=text.loc[sub.index] if text is not None else None,
                    textposition="outside", cliponaxis=False,
                    hovertemplate=f"<b>%{{y}}</b><br>{xtitle or x}: %{{x:,.1f}}<extra></extra>")
    fig.update_layout(title=title, barmode="overlay", yaxis=dict(autorange="reversed"))
    if xtitle:
        fig.update_xaxes(title=xtitle)
    return fig


MONEY_COLS = {"Sales": st.column_config.NumberColumn(format="$%.0f"),
              "Gross Profit": st.column_config.NumberColumn(format="$%.0f")}

# =========================================================================== PRODUCT OVERVIEW
with tab_prod:
    left, right = st.columns([3, 2])
    with left:
        f = division_bars(prod, "Gross Profit", "Product", "Gross profit by product (label = gross margin)",
                          text=prod["Margin %"].map(lambda v: f"{v:.0f}%"),
                          xtitle="Gross profit ($)", hl=match if search else None)
        st.plotly_chart(style_fig(f, height=520), width="stretch")
    with right:
        s = prod.sort_values("Sales", ascending=False)
        f = go.Figure()
        f.add_bar(y=s["Product"], x=s["Revenue Share %"], orientation="h", name="Revenue",
                  marker_color=SALES_COLOR)
        f.add_bar(y=s["Product"], x=s["Profit Share %"], orientation="h", name="Profit",
                  marker_color=PROFIT_COLOR)
        f.update_layout(title="Revenue share vs profit share (%)", barmode="group",
                        yaxis=dict(autorange="reversed"))
        st.plotly_chart(style_fig(f, height=520), width="stretch")

    st.markdown("#### Product margin leaderboard")
    table = prod[match][["Product", "Division", "Sales", "Gross Profit", "Margin %", "Margin Rank",
                         "Profit per Unit", "Units", "Profit Share %", "Role", "Action", "Risk Segment"]]
    st.dataframe(
        table, hide_index=True, width="stretch",
        column_config={
            **MONEY_COLS,
            "Margin %": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100),
            "Margin Rank": st.column_config.NumberColumn(format="%d", help="1 = highest margin"),
            "Profit per Unit": st.column_config.NumberColumn(format="$%.2f"),
            "Units": st.column_config.NumberColumn(format="%d"),
            "Profit Share %": st.column_config.NumberColumn(format="%.2f%%"),
        })
    st.download_button("Download this table (CSV)", table.to_csv(index=False).encode(),
                       "product_profitability.csv", "text/csv")

    a, b = st.columns(2)
    with a:
        m = df.groupby("Order Month", as_index=False).agg(
            Sales=("Sales", "sum"), **{"Gross Profit": ("Gross Profit", "sum")})
        f = go.Figure()
        f.add_scatter(x=m["Order Month"], y=m["Sales"], name="Sales", line=dict(color=SALES_COLOR, width=3))
        f.add_scatter(x=m["Order Month"], y=m["Gross Profit"], name="Gross profit",
                      line=dict(color=PROFIT_COLOR, width=3))
        f.update_layout(title="Monthly sales and gross profit")
        f.update_yaxes(tickprefix="$")
        st.plotly_chart(style_fig(f, height=340), width="stretch")
    with b:
        yoy = year_over_year(base, "Sales")
        f = go.Figure()
        years = [c for c in yoy.columns if c != "Month"]
        for i, yr in enumerate(years):
            last = i == len(years) - 1
            f.add_scatter(x=yoy["Month"], y=yoy[yr], name=str(yr),
                          line=dict(color=PROFIT_COLOR if last else SALES_COLOR, width=3 if last else 2))
        growth = (yoy[years[-1]].sum() / yoy[years[0]].sum() - 1) * 100 if len(years) > 1 else None
        f.update_layout(title="Sales by month, year on year" + (f" ({growth:+.0f}% total)" if growth is not None else ""))
        f.update_xaxes(tickvals=list(range(1, 13)),
                       ticktext=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
        f.update_yaxes(tickprefix="$")
        st.plotly_chart(style_fig(f, height=340), width="stretch")
        st.caption("Ignores the date filter so every year shows. Division and repeat-line filters still apply.")

# =========================================================================== DIVISION
with tab_div:
    a, b = st.columns(2)
    with a:
        f = go.Figure()
        f.add_bar(x=div["Division"], y=div["Sales"], name="Sales", marker_color=SALES_COLOR)
        f.add_bar(x=div["Division"], y=div["Gross Profit"], name="Gross profit", marker_color=PROFIT_COLOR)
        f.update_layout(title="Sales vs gross profit by division", barmode="group")
        f.update_yaxes(tickprefix="$")
        st.plotly_chart(style_fig(f, height=380), width="stretch")
    with b:
        f = go.Figure()
        f.add_bar(x=div["Division"], y=div["Weighted Margin %"], name="Weighted by sales", marker_color=PROFIT_COLOR,
                  text=div["Weighted Margin %"].round(1), textposition="outside")
        f.add_bar(x=div["Division"], y=div["Simple Avg Margin %"], name="Simple average", marker_color=SALES_COLOR,
                  text=div["Simple Avg Margin %"].round(1), textposition="outside")
        f.update_layout(title="Average gross margin: weighted vs simple (%)", barmode="group")
        f.update_yaxes(range=[0, 100])
        st.plotly_chart(style_fig(f, height=380), width="stretch")
    top_div = div.iloc[0]
    st.markdown(f'<div class="section-note">The weighted margin gives big sellers more say, so it shows the true '
                f'profitability of the division. The simple average treats a $12 product like a $28,000 one. '
                f'{top_div["Division"]} is {top_div["Revenue Share %"]:.0f}% of sales, so the other divisions '
                f'look small next to it.</div>', unsafe_allow_html=True)

    a, b = st.columns(2)
    with a:
        f = px.box(prod, x="Division", y="Margin %", color="Division", points="all",
                   color_discrete_map=DIVISION_COLORS, hover_name="Product")
        f.update_layout(title="Spread of product margins within each division")
        st.plotly_chart(style_fig(f, height=380, legend=False), width="stretch")
    with b:
        f = go.Figure()
        f.add_bar(x=reg["Region"], y=reg["Revenue Share %"], name="Revenue share", marker_color=SALES_COLOR)
        f.add_bar(x=reg["Region"], y=reg["Profit Share %"], name="Profit share", marker_color=PROFIT_COLOR)
        f.update_layout(title="Region: revenue share vs profit share (%)", barmode="group")
        st.plotly_chart(style_fig(f, height=380), width="stretch")

    st.markdown("#### Division summary")
    st.dataframe(div[["Division", "Products", "Sales", "Gross Profit", "Weighted Margin %", "Simple Avg Margin %",
                      "Revenue Share %", "Profit Share %"]], hide_index=True, width="stretch",
                 column_config={**MONEY_COLS,
                                **{c: st.column_config.NumberColumn(format="%.1f%%") for c in
                                   ["Weighted Margin %", "Simple Avg Margin %", "Revenue Share %", "Profit Share %"]}})
    st.markdown("#### Region summary")
    st.dataframe(reg[["Region", "Sales", "Gross Profit", "Margin %", "Revenue Share %", "Profit Share %"]],
                 hide_index=True, width="stretch",
                 column_config={**MONEY_COLS,
                                **{c: st.column_config.NumberColumn(format="%.1f%%") for c in
                                   ["Margin %", "Revenue Share %", "Profit Share %"]}})

# =========================================================================== COST & RISK
with tab_diag:
    flagged = prod["Margin %"] < threshold
    f = go.Figure()
    top_x = max(prod["Sales"].max(), prod["Cost"].max()) * 1.6
    lo = max(min(prod["Sales"].min(), prod["Cost"].min()) * 0.6, 1)
    xs = [lo, top_x]
    f.add_scatter(x=xs, y=xs, mode="lines", name="Break-even (cost = sales)",
                  line=dict(color=MUTED, dash="dot", width=1.5), hoverinfo="skip")
    f.add_scatter(x=xs, y=[v * (1 - threshold / 100) for v in xs], mode="lines",
                  name=f"{threshold}% margin line", line=dict(color=RISK, dash="dash", width=1.5), hoverinfo="skip")
    for is_flag, label, color in [(False, "At or above threshold", "#6B3F2A"), (True, "Below threshold", RISK)]:
        sub = prod[flagged == is_flag]
        if sub.empty:
            continue
        opac = [0.9 if (not search or match.loc[i]) else 0.2 for i in sub.index]
        f.add_scatter(x=sub["Sales"], y=sub["Cost"], mode="markers+text" if is_flag else "markers",
                      name=label, text=sub["Product"],
                      textposition="top center", textfont=dict(size=11, color=RISK),
                      marker=dict(color=color, size=(sub["Units"] ** 0.5 / 3).clip(lower=9, upper=40),
                                  line=dict(color="white", width=1), opacity=opac),
                      customdata=sub[["Margin %"]],
                      hovertemplate="<b>%{text}</b><br>Sales $%{x:,.0f}<br>Cost $%{y:,.0f}"
                                    "<br>Margin %{customdata[0]:.1f}%<extra></extra>")
    f.update_layout(title="Cost vs sales (log scale): closer to the dotted line means thinner margin")
    f.update_xaxes(type="log", title="Sales ($)")
    f.update_yaxes(type="log", title="Cost ($)")
    st.plotly_chart(style_fig(f, height=520), width="stretch")

    a, b = st.columns([2, 3])
    with a:
        st.markdown(f"#### Margin risk flags (below {threshold}%)")
        if flagged.any():
            st.dataframe(prod[flagged][["Product", "Division", "Sales", "Gross Profit", "Margin %", "Action"]],
                         hide_index=True, width="stretch",
                         column_config={**MONEY_COLS, "Margin %": st.column_config.NumberColumn(format="%.1f%%")})
        else:
            st.success("No products fall below the threshold.")
        st.markdown('<div class="section-note">Risk bands: High risk is below the slider value, Moderate is up to '
                    f'{HEALTHY_MARGIN:.0f}%, Healthy is above.</div>', unsafe_allow_html=True)
    with b:
        cost_share = prod.assign(**{"Cost % of Sales": 100 - prod["Margin %"]}).sort_values("Cost % of Sales", ascending=False)
        f = division_bars(cost_share, "Cost % of Sales", "Product", "How much of each sales dollar goes to cost (%)",
                          xtitle="Cost as % of sales", hl=match if search else None)
        st.plotly_chart(style_fig(f, height=430), width="stretch")

    out = flag_outliers(prod)
    odd = out[out["Margin Outlier"]]
    if len(odd):
        st.markdown(f'<div class="insight risk"><b>Statistical outlier:</b> '
                    f'{", ".join(odd["Product"])} sit(s) more than 2 standard deviations away from the average '
                    f'product margin.</div>', unsafe_allow_html=True)

    st.markdown("#### Margin stability over time")
    vol = margin_volatility(df)
    measured, total = len(vol), len(prod)
    if measured and vol["Std Dev (pts)"].max() < 0.01:
        st.markdown(f'<div class="insight good"><b>Margins do not move.</b> Each product is sold at one fixed price '
                    f'and one fixed unit cost, so month-to-month margin volatility is zero for the {measured} of '
                    f'{total} products that have at least 6 months with $25+ of sales. The other {total - measured} '
                    f'are too small to measure. In real data you would expect some variation, so this most likely '
                    f'comes from how the dataset was built.</div>', unsafe_allow_html=True)
    elif measured:
        st.caption(f"{measured} of {total} products have enough months to measure.")
        st.dataframe(vol, hide_index=True, width="stretch")
    else:
        st.info("Not enough months of data in this selection to measure volatility.")
    mm = monthly_margin(df, "Division")
    f = px.line(mm, x="Order Month", y="Margin %", color="Division", color_discrete_map=DIVISION_COLORS)
    f.update_layout(title="Monthly gross margin by division (%): moves only through product mix")
    f.update_traces(line=dict(width=3))
    st.plotly_chart(style_fig(f, height=330), width="stretch")


def pareto_fig(p, n, value, title):
    f = make_subplots(specs=[[{"secondary_y": True}]])
    f.add_bar(x=p["Product"], y=p[value], name=value,
              marker_color=[DIVISION_COLORS.get(d, MUTED) for d in p["Division"]], secondary_y=False)
    f.add_scatter(x=p["Product"], y=p["Cumulative %"], name="Cumulative %", mode="lines+markers",
                  line=dict(color=CUMULATIVE, width=2.5), marker=dict(size=6), secondary_y=True)
    f.add_hline(y=80, line=dict(color=RISK, dash="dash", width=1.5), secondary_y=True,
                annotation_text="80%", annotation_position="top right", annotation_font_color=RISK)
    f.update_yaxes(title_text=f"{value} ($)", secondary_y=False, tickprefix="$")
    f.update_yaxes(title_text="Cumulative %", range=[0, 102], tickvals=[0, 20, 40, 60, 80, 100],
                   secondary_y=True, showgrid=False)
    f.update_xaxes(tickangle=-40)
    f.update_layout(title=title)
    return style_fig(f, height=430, legend=False)


# =========================================================================== CONCENTRATION
with tab_conc:
    pg, ng = pareto(prod, "Gross Profit")
    ps, ns = pareto(prod, "Sales")
    a, b = st.columns(2)
    a.metric("Products making 80% of profit", f"{ng} of {len(prod)}", f"{ng / len(prod) * 100:.0f}% of the range",
             delta_color="off", delta_arrow="off", border=True)
    b.metric("Products making 80% of revenue", f"{ns} of {len(prod)}", f"{ns / len(prod) * 100:.0f}% of the range",
             delta_color="off", delta_arrow="off", border=True)
    st.plotly_chart(pareto_fig(pg, ng, "Gross Profit", "Pareto: gross profit by product"), width="stretch")
    st.plotly_chart(pareto_fig(ps, ns, "Sales", "Pareto: revenue by product"), width="stretch")

    st.markdown("#### Geographic and customer dependence")
    states = state_summary(df)
    sp, nst = pareto(states, "Gross Profit")
    a, b = st.columns(2)
    with a:
        t = sp.head(10).sort_values("Gross Profit")
        f = go.Figure(go.Bar(x=t["Gross Profit"], y=t["State/Province"], orientation="h", marker_color=PROFIT_COLOR,
                             text=t["Cumulative %"].map(lambda v: f"{v:.0f}% cumulative"), textposition="outside",
                             cliponaxis=False))
        f.update_layout(title=f"Top 10 states by profit ({nst} of {len(states)} states make 80%)")
        st.plotly_chart(style_fig(f, height=400, legend=False), width="stretch")
    with b:
        cust = top_customers(df, 10)
        total_cust = df["Customer ID"].nunique()
        share10 = cust["Profit Share %"].sum()
        st.metric("Profit from the top 10 customers", pct(share10), f"out of {total_cust:,} customers",
                  delta_color="off", delta_arrow="off", border=True)
        st.dataframe(cust, hide_index=True, width="stretch",
                     column_config={**MONEY_COLS, "Profit Share %": st.column_config.NumberColumn(format="%.2f%%")})
        st.caption("No single customer matters much: customer dependence is low.")

# =========================================================================== FACTORIES
with tab_fact:
    fac = factory_summary(df)
    st.markdown("Each product is made at one factory (mapping from the project brief). "
                "This shows which factories carry the profit and which are a margin risk.")
    a, b = st.columns([3, 2])
    with a:
        f = go.Figure()
        f.add_bar(x=fac["Factory"], y=fac["Gross Profit"], name="Gross profit", marker_color=PROFIT_COLOR,
                  text=fac["Margin %"].map(lambda v: f"{v:.0f}% margin"), textposition="outside", cliponaxis=False)
        f.update_layout(title="Gross profit by factory (label = gross margin)")
        f.update_yaxes(tickprefix="$")
        st.plotly_chart(style_fig(f, height=400, legend=False), width="stretch")
    with b:
        geo = fac.merge(FACTORIES, on="Factory")
        f = px.scatter_geo(geo, lat="Latitude", lon="Longitude", size="Gross Profit", hover_name="Factory",
                           hover_data={"Gross Profit": ":$,.0f", "Margin %": ":.1f", "Latitude": False, "Longitude": False},
                           scope="usa", size_max=45, color_discrete_sequence=[PROFIT_COLOR])
        f.update_layout(title="Factory locations (bubble = gross profit)")
        st.plotly_chart(style_fig(f, height=400, legend=False), width="stretch")
    st.dataframe(fac[["Factory", "Products", "Sales", "Gross Profit", "Margin %", "Revenue Share %", "Profit Share %"]],
                 hide_index=True, width="stretch",
                 column_config={**MONEY_COLS,
                                **{c: st.column_config.NumberColumn(format="%.1f%%") for c in
                                   ["Margin %", "Revenue Share %", "Profit Share %"]}})
    weak = fac[(fac["Margin %"] < threshold) | (fac["Profit Share %"] < MARGINAL_SHARE)]
    if len(weak):
        st.markdown(f'<div class="insight risk"><b>Factories to watch:</b> {", ".join(weak["Factory"])} '
                    f'earn under {MARGINAL_SHARE}% of profit or sit below the {threshold}% margin line.</div>',
                    unsafe_allow_html=True)
    st.caption("Routes and shipping cost cannot be analysed: the file has no usable ship dates or shipping cost.")

# =========================================================================== ACTIONS
with tab_act:
    st.markdown("Each product gets one recommended action from simple, visible rules (listed below the table).")
    counts = prod["Action"].value_counts()
    cols = st.columns(4)
    for col, name in zip(cols, [ACTION_PROTECT, ACTION_MAINTAIN, ACTION_REPRICE, ACTION_REVIEW]):
        col.metric(name, int(counts.get(name, 0)), border=True)
    order = {ACTION_REPRICE: 0, ACTION_REVIEW: 1, ACTION_PROTECT: 2, ACTION_MAINTAIN: 3}
    act = prod.assign(_o=prod["Action"].map(order)).sort_values(["_o", "Gross Profit"], ascending=[True, False])
    st.dataframe(act[["Action", "Product", "Division", "Sales", "Gross Profit", "Margin %", "Profit Share %",
                      "Revenue Share %"]], hide_index=True, width="stretch",
                 column_config={**MONEY_COLS, "Margin %": st.column_config.NumberColumn(format="%.1f%%"),
                                "Profit Share %": st.column_config.NumberColumn(format="%.2f%%"),
                                "Revenue Share %": st.column_config.NumberColumn(format="%.2f%%")})
    protect = prod[prod["Action"] == ACTION_PROTECT]
    reprice = prod[prod["Action"] == ACTION_REPRICE]
    review = prod[prod["Action"] == ACTION_REVIEW]
    st.markdown("#### What to do")
    if len(protect):
        st.markdown(f"- **Protect** {', '.join(protect['Product'])}. Together they earn "
                    f"{protect['Profit Share %'].sum():.0f}% of profit. Keep supply, pricing and promotions stable.")
    for _, r in reprice.iterrows():
        gain = max(0, HEALTHY_MARGIN / 100 * r["Sales"] - r["Gross Profit"])
        st.markdown(f"- **Reprice or renegotiate cost on {r['Product']}.** Its margin is {r['Margin %']:.1f}% "
                    f"(profit per unit ${r['Profit per Unit']:.2f}). Reaching {HEALTHY_MARGIN:.0f}% would add about "
                    f"${gain:,.0f} a period.")
    if len(review):
        st.markdown(f"- **Review {len(review)} products for discontinuation:** {', '.join(review['Product'])}. "
                    f"Together they earn {review['Profit Share %'].sum():.1f}% of profit.")
    st.markdown(f"""
**Rules used**
- *{ACTION_REPRICE}*: margin below the risk threshold ({threshold}%) and at least {MARGINAL_SHARE}% of revenue.
- *{ACTION_REVIEW}*: under {MARGINAL_SHARE}% of profit and under {MARGINAL_SHARE}% of revenue.
- *{ACTION_PROTECT}*: at least {CORE_SHARE:.0f}% of profit and margin above the threshold.
- *{ACTION_MAINTAIN}*: everything else.
""")

# =========================================================================== NOTES
with tab_notes:
    raw_full = get_data(False)
    lag = (raw_full["Ship Date"] - raw_full["Order Date"]).dt.days
    st.markdown("#### What we found in the data")
    st.markdown(f"""
- **Size and quality:** {report['raw_rows']:,} rows, 18 columns, no missing values. Gross profit equals sales minus cost on every row.
- **Repeat lines:** {report['repeat_lines']} rows are identical to another row in every column except Row ID ({money(report['repeat_sales'])}, {report['repeat_sales_share']:.1f}% of sales, all Chocolate). They are removed by default, leaving {report['clean_rows']:,} rows. Untick the sidebar box to keep them.
- **Orders:** Order ID is country + year + customer + product, so it is not a real order number ({report['order_ids']:,} distinct values). One customer on one day is counted as one order ({report['orders']:,}).
- **Dates:** orders run from {raw_full['Order Date'].min():%d %b %Y} to {raw_full['Order Date'].max():%d %b %Y}. Ship dates fall {lag.min():,} to {lag.max():,} days *after* the order date (2.5 to 4.5 years), so they are placeholders and shipping speed is not analysed.
- **Fixed prices:** every product has one unit price and one unit cost for the whole period, so product margins never change over time.
- **Labels:** "Wonka Bar -Scrumdiddlyumptious" was missing a space and has been corrected. Fizzy Lifting Drinks was labelled **{report['fizzy_raw_division']}** in the CSV but its product code is OTH and the project brief lists it under Other, so it is moved to Other.
- **Order IDs** contain "2021" even though orders are dated 2024 and 2025. They are not used.
- **Geography:** {(raw_full['Country/Region'] == 'Canada').sum()} rows are Canadian, the rest are US. Factory locations and the product-to-factory table come from the project brief. There is no shipping cost, so route efficiency cannot be measured.
""")
    st.markdown("#### How the numbers are calculated")
    st.markdown(f"""
| Measure | Formula |
|---|---|
| Gross margin | Gross profit / Sales x 100 |
| Profit per unit | Gross profit / Units |
| Revenue share | Product sales / Total sales x 100 |
| Profit share | Product gross profit / Total gross profit x 100 |
| Weighted division margin | Division gross profit / Division sales |
| Orders | Distinct customer + order-date pairs |
| KPI change | Compared with the previous period of the same length, if the data goes back that far |
| Risk bands | High risk: below the slider ({threshold}%). Moderate: up to {HEALTHY_MARGIN:.0f}%. Healthy: above |
| Role | Core earner: {CORE_SHARE:.0f}%+ of profit. Supporting: {MARGINAL_SHARE}% to {CORE_SHARE:.0f}%. Marginal: under {MARGINAL_SHARE}% |
| Action | See the Actions tab |
| Pareto | Products sorted by profit (or sales); count needed to pass 80% cumulative |
| Margin volatility | Std-dev of monthly margin, for products with 6+ months of $25+ sales |
""")

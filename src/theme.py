"""Colours, number formats, CSS and the shared Plotly look."""
import plotly.graph_objects as go

INK = "#1E2A3A"
MUTED = "#6B7280"
BORDER = "#E8E2DA"
CARD = "#FFFFFF"
GRID = "#EEE9E2"
RISK = "#B3261E"
GOOD = "#2E7D5B"
CUMULATIVE = "#1E2A3A"
# Measure colours: kept apart from the division colours so brown only ever means "Chocolate"
SALES_COLOR = "#8E9AAB"
PROFIT_COLOR = "#2B4C9B"

DIVISION_COLORS = {
    "Chocolate": "#A17B6A",
    "Other": "#20C4D3",
    "Sugar": "#CF104D",
}

FONT = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"


def money(x: float, decimals: int = 0) -> str:
    return f"${x:,.{decimals}f}"


def pct(x: float, decimals: int = 1) -> str:
    return f"{x:.{decimals}f}%"


def style_fig(fig: go.Figure, height: int = 380, legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=20, t=78, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, size=13, color=INK),
        title=dict(font=dict(size=16, color=INK), x=0, xanchor="left"),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0,
                    title_text="", font=dict(size=12)),
        hoverlabel=dict(bgcolor="white", font_size=12, bordercolor=BORDER),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=BORDER)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=BORDER)
    return fig


CSS = f"""
<style>
  .block-container {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1280px; }}
  #MainMenu, footer {{ visibility: hidden; }}

  .hero {{
    background: linear-gradient(120deg, #3A2218 0%, #6B3F2A 55%, #8C4A33 100%);
    border-radius: 16px; padding: 26px 32px; margin-bottom: 20px; color: #FFF7EF;
  }}
  .hero h1 {{ margin: 0; font-size: 1.9rem; font-weight: 700; color: #FFF7EF; letter-spacing: -0.01em; }}
  .hero p  {{ margin: 6px 0 0 0; font-size: 0.98rem; color: #EBD9CB; }}

  div[data-testid="stMetric"] {{
    background: {CARD}; border: 1px solid {BORDER}; border-radius: 12px; padding: 14px 18px;
  }}
  div[data-testid="stMetricLabel"] p {{
    font-size: 0.78rem; text-transform: uppercase; letter-spacing: .06em; color: {MUTED};
  }}
  div[data-testid="stMetricValue"] {{ font-weight: 700; color: {INK}; font-size: 1.65rem; }}
  div[data-testid="stMetricValue"] > div {{ overflow: visible; text-overflow: clip; }}

  .insight {{
    background: {CARD}; border: 1px solid {BORDER}; border-left: 4px solid #7A3E2B;
    border-radius: 10px; padding: 12px 16px; margin-bottom: 10px; font-size: 0.93rem; line-height: 1.45;
  }}
  .insight.risk {{ border-left-color: {RISK}; }}
  .insight.good {{ border-left-color: {GOOD}; }}
  .insight b {{ color: {INK}; }}

  .section-note {{ color: {MUTED}; font-size: 0.9rem; margin: -6px 0 10px 0; }}

  button[data-baseweb="tab"] {{ font-weight: 600; }}
  section[data-testid="stSidebar"] {{ border-right: 1px solid {BORDER}; }}
  .brand {{ font-weight: 800; font-size: 1.15rem; color: #6B3F2A; letter-spacing: -0.01em; }}
  .brand-sub {{ color: {MUTED}; font-size: .8rem; margin-bottom: 8px; }}
</style>
"""

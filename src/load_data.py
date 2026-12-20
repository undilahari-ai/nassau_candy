"""Load and clean the Nassau Candy sales data.

Cleaning steps (each one is reported by `cleaning_report`):
1. Trim stray spaces in text columns.
2. Parse day-month-year dates.
3. Standardise product labels ("Wonka Bar -Scrumdiddlyumptious" is missing a space).
4. Standardise division labels from the Product ID prefix (CHO / OTH / SUG).
   The CSV puts Fizzy Lifting Drinks in Sugar, but its ID is OTH and the project brief lists it as Other.
5. Drop zero or negative sales / units rows.
6. Flag exact repeat lines (identical in every column except Row ID). They are removed by
   default because they may be double entries; `drop_repeats=False` keeps them.
7. Add a customer-day "Order Key". Order ID is country + year + customer + product, so it is
   not a real order number; one customer buying on one day counts as one order.
8. Add the factory for each product (from the project brief).
"""
from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "Nassau Candy Distributor.csv"

DIVISION_BY_PREFIX = {"CHO": "Chocolate", "OTH": "Other", "SUG": "Sugar"}

# Product -> factory, from the project brief
FACTORY_BY_PRODUCT = {
    "Nutty Crunch Surprise": "Lot's O' Nuts",
    "Fudge Mallows": "Lot's O' Nuts",
    "Scrumdiddlyumptious": "Lot's O' Nuts",
    "Milk Chocolate": "Wicked Choccy's",
    "Triple Dazzle Caramel": "Wicked Choccy's",
    "Laffy Taffy": "Sugar Shack",
    "SweeTARTS": "Sugar Shack",
    "Nerds": "Sugar Shack",
    "Fun Dip": "Sugar Shack",
    "Fizzy Lifting Drinks": "Sugar Shack",
    "Everlasting Gobstopper": "Secret Factory",
    "Lickable Wallpaper": "Secret Factory",
    "Wonka Gum": "Secret Factory",
    "Hair Toffee": "The Other Factory",
    "Kazookles": "The Other Factory",
}

# Factory coordinates, from the project brief
FACTORIES = pd.DataFrame(
    [("Lot's O' Nuts", 32.881893, -111.768036),
     ("Wicked Choccy's", 32.076176, -81.088371),
     ("Sugar Shack", 48.11914, -96.18115),
     ("Secret Factory", 41.446333, -90.565487),
     ("The Other Factory", 35.1175, -89.971107)],
    columns=["Factory", "Latitude", "Longitude"])


def clean(df: pd.DataFrame, drop_repeats: bool = True) -> pd.DataFrame:
    """Return a cleaned copy of the raw dataframe."""
    df = df.copy()
    raw_rows = len(df)

    # 1. Trim stray spaces in all text columns
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype(str).str.strip()

    # 2. Dates are day-month-year
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%d-%m-%Y")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%d-%m-%Y")

    # 3. Label harmonisation: "Wonka Bar -Scrumdiddlyumptious" is missing a space
    df["Product Name"] = (
        df["Product Name"]
        .str.replace(r"\s*-\s*", " - ", regex=True)
        .str.replace(r"\s+", " ", regex=True)
    )
    df["Product"] = df["Product Name"].str.replace("Wonka Bar - ", "", regex=False)

    # 4. Division follows the Product ID prefix (fixes Fizzy Lifting Drinks: Sugar -> Other)
    df["Division"] = df["Product ID"].str[:3].map(DIVISION_BY_PREFIX).fillna(df["Division"])

    # 5. Remove rows that cannot be analysed
    df = df[(df["Sales"] > 0) & (df["Units"] > 0)]

    # 6. Exact repeat lines: identical in every column except Row ID
    content_cols = [c for c in df.columns if c != "Row ID"]
    df["Repeat Line"] = df.duplicated(subset=content_cols, keep="first")
    if drop_repeats:
        df = df[~df["Repeat Line"]]

    # 7. Real order key: one customer on one day
    df["Order Key"] = df["Customer ID"].astype(str) + "|" + df["Order Date"].dt.strftime("%Y-%m-%d")

    # 8. Factory
    df["Factory"] = df["Product"].map(FACTORY_BY_PRODUCT)

    # Helpful time buckets
    df["Order Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    df["Order Quarter"] = df["Order Date"].dt.to_period("Q").astype(str)
    df["Order Year"] = df["Order Date"].dt.year

    # Row-level margin
    df["Margin %"] = df["Gross Profit"] / df["Sales"] * 100
    df.attrs["raw_rows"] = raw_rows
    return df.reset_index(drop=True)


def load_data(path: Path = DATA_PATH, drop_repeats: bool = True) -> pd.DataFrame:
    return clean(pd.read_csv(path), drop_repeats=drop_repeats)


def cleaning_report(path: Path = DATA_PATH) -> dict:
    """Numbers that describe what cleaning changed (used on the Data notes tab)."""
    raw = pd.read_csv(path)
    kept = clean(raw, drop_repeats=False)
    repeats = kept[kept["Repeat Line"]]
    fizzy_raw = raw.loc[raw["Product Name"].str.contains("Fizzy"), "Division"].iloc[0]
    return {
        "raw_rows": len(raw),
        "repeat_lines": int(len(repeats)),
        "repeat_sales": float(repeats["Sales"].sum()),
        "repeat_sales_share": float(repeats["Sales"].sum() / kept["Sales"].sum() * 100),
        "clean_rows": int(len(kept) - len(repeats)),
        "order_ids": int(raw["Order ID"].nunique()),
        "orders": int(kept.loc[~kept["Repeat Line"], "Order Key"].nunique()),
        "fizzy_raw_division": fizzy_raw,
    }

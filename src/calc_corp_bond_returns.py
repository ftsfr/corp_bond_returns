"""Value-weighted corporate bond portfolios sorted on credit spread.

Rows of the Open Source Bond Asset Pricing panel are bond-months. On the row of month t:

- `ret_vw` is the bond's total return from the end of month t-1 to the end of month t.
- `cs` and `mcap_e` are the credit spread and the market value at the end of month t.

A portfolio held during month t can only use what was known at the end of month t-1. So
bonds are sorted on `cs`, and weighted by `mcap_e`, from the row of month t-1. This is the
timing of Dickerson, Robotti and Rossetti (2026, arXiv 2604.07880, sec. 3), who built the
panel. Sorting on the `cs` that sits next to `ret_vw` would be look-ahead: a bond whose
price fell during month t has a wide spread at the end of month t.
"""

import pandas as pd

import chartbook

BASE_DIR = chartbook.env.get_project_root()
DATA_DIR = BASE_DIR / "_data"

SIGNAL_COL = "cs"
WEIGHT_COL = "mcap_e"
RETURN_COL = "ret_vw"
N_PORTFOLIOS = 10


def load_bond_panel(columns, data_dir=DATA_DIR):
    """Load the named columns of the bond panel, which has about 145 in all."""
    panel = pd.read_parquet(data_dir / "corporate_bond_returns.parquet", columns=columns)
    # The 2026 release stores the dates in microseconds
    return panel.astype({"date": "datetime64[ns]"} if "date" in panel else {})


def assign_cs_deciles(df, cs_col=SIGNAL_COL):
    """
    Assign deciles based on the credit spread column within each date.

    Every bond with a credit spread on that date takes part, whether or not it has a
    return in the next month. Decile 1 has the lowest spreads.
    """

    def deciles(cs):
        if cs.count() < N_PORTFOLIOS:
            return pd.Series(float("nan"), index=cs.index)
        return pd.qcut(cs, N_PORTFOLIOS, labels=False, duplicates="drop") + 1.0

    df = df.copy()
    df["cs_decile"] = df.groupby("date")[cs_col].transform(deciles)
    return df


def attach_prior_month_sort(df, cs_col=SIGNAL_COL, value_col=WEIGHT_COL):
    """
    Give each bond-month the decile and the market value of the calendar month before.

    The join is on the exact next month. Shifting each bond's rows by one would carry a
    stale spread across months for which the bond has no row.

    Returns a DataFrame with the columns of `df` other than `cs_col` and `value_col`, plus
    `cs_decile` and `weight`. Bond-months with no credit spread the month before are left out.
    """
    formation = assign_cs_deciles(df[["cusip", "date", cs_col, value_col]], cs_col)
    formation = formation.dropna(subset=["cs_decile"])
    formation["month"] = formation["date"].dt.to_period("M") + 1
    formation = formation.rename(columns={value_col: "weight"})

    holding = df.drop(columns=[cs_col, value_col])
    holding["month"] = holding["date"].dt.to_period("M")
    return holding.merge(
        formation[["cusip", "month", "cs_decile", "weight"]],
        on=["cusip", "month"],
        validate="one_to_one",
    ).drop(columns="month")


def calc_value_weighted_decile_returns(df, value_col="weight", ret_col=RETURN_COL):
    """
    Calculate value-weighted bond returns by date and cs_decile.

    Parameters:
        df: DataFrame with cs_decile and the weight assigned
        value_col: Name of the weight column
        ret_col: Name of the return column
    """
    df = df.dropna(subset=["cs_decile"])

    def weighted_return(x):
        weights = x[value_col]
        returns = x[ret_col]
        mask = weights.notna() & returns.notna()
        if mask.sum() == 0:
            return pd.NA
        return (returns[mask] * weights[mask]).sum() / weights[mask].sum()

    agg = (
        df.groupby(["date", "cs_decile"])
        .apply(weighted_return, include_groups=False)
        .reset_index(name="weighted_bond_ret")
    )
    pivoted = agg.pivot(index="date", columns="cs_decile", values="weighted_bond_ret")
    pivoted = pivoted.sort_index(axis=1)
    return pivoted


def calc_corp_bond_returns(
    data_dir=DATA_DIR, cs_col=SIGNAL_COL, value_col=WEIGHT_COL, ret_col=RETURN_COL
):
    """Monthly returns (rows) of the ten credit spread portfolios (columns)."""
    panel = load_bond_panel(
        ["cusip", "date", cs_col, value_col, ret_col], data_dir=data_dir
    )
    sorted_bonds = attach_prior_month_sort(panel, cs_col=cs_col, value_col=value_col)
    return calc_value_weighted_decile_returns(sorted_bonds, ret_col=ret_col)


if __name__ == "__main__":
    value_weighted = calc_corp_bond_returns(data_dir=DATA_DIR)
    value_weighted.to_parquet(DATA_DIR / "corp_bond_portfolio_returns.parquet")

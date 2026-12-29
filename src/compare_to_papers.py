"""
Compare our portfolios with the published numbers. Writes two tables to _output:

- table_1.csv: Table 1, Panel A of Dickerson, Robotti, and Rossetti (2026). The published
  dataset is the `cs` row. The other six signals go through the same code, so they check it.
- hkm_comparison.csv: our ten portfolios next to those that He, Kelly, and Manela (2017) post
"""

import numpy as np
import pandas as pd

import calc_corp_bond_returns as calc
from pull_he_kelly_manela import MONTHLY

DATA_DIR = calc.DATA_DIR
OUTPUT_DIR = calc.BASE_DIR / "_output"

# Table 1, Panel A, columns "Adj. Signal (2)" (arXiv 2604.07880, p. 37). Decile 10 minus
# decile 1: percent a month, September 2002 to December 2024, 268 months.
SAMPLE = slice("2002-09", "2024-12")
TABLE_1 = pd.DataFrame(
    {
        "ytm": [1.05, 2.63, 0.54],
        "cs": [0.96, 2.52, 0.50],
        "bbtm": [0.75, 1.80, 0.35],
        "dcs6": [-0.50, -2.52, -0.29],
        "val_ipr": [0.51, 2.68, 0.31],
        "val_hz": [0.45, 2.29, 0.12],
        "str": [-0.09, -0.51, 0.12],
    },
    index=["mean", "t", "alpha"],
).T


def newey_west_t(x, lags=4):
    """t-statistic of the mean, with Bartlett weights. 4 lags = floor(268 ** 0.25)."""
    x = np.asarray(x, dtype=float)
    e = x - x.mean()
    variance = e @ e / len(e)
    for lag in range(1, lags + 1):
        variance += 2 * (1 - lag / (lags + 1)) * (e[lag:] @ e[:-lag]) / len(e)
    return x.mean() / np.sqrt(variance / len(e))


def market_excess_return(panel):
    """Return of all bonds over the bill rate, weighted by value at the start of the month."""
    df = panel.dropna(subset=["ret_vw", "mcap_s"])
    weighted = (df["ret_vw"].astype(float) - df["rfret"]) * df["mcap_s"]
    return weighted.groupby(df["date"]).sum() / df.groupby("date")["mcap_s"].sum()


def long_short(panel, signal):
    """Decile 10 minus decile 1 of a sort on `signal`."""
    df = panel[["cusip", "date", signal, calc.WEIGHT_COL, calc.RETURN_COL]]
    deciles = calc.calc_value_weighted_decile_returns(
        calc.attach_prior_month_sort(df, cs_col=signal)
    ).astype(float)
    return deciles[10] - deciles[1]


def table_1_row(spread, market):
    """Mean, t-statistic, and alpha on the bond market, in percent a month."""
    spread = spread.loc[SAMPLE].dropna()
    market = market.loc[spread.index]
    beta = np.cov(spread, market)[0, 1] / market.var()
    return {
        "mean": 100 * spread.mean(),
        "t": newey_west_t(spread),
        "alpha": 100 * (spread.mean() - beta * market.mean()),
        "months": len(spread),
    }


def load_portfolios(data_dir=DATA_DIR):
    """The published file as a table: months in rows, portfolios 1 to 10 in columns."""
    df = pd.read_parquet(data_dir / "ftsfr_corp_bond_portfolio_returns.parquet")
    wide = df.pivot(index="ds", columns="unique_id", values="y").astype(float)
    return wide.set_axis(wide.columns.astype(float).astype(int), axis=1).sort_index(axis=1)


def load_hkm(data_dir=DATA_DIR):
    """Their corporate bond portfolios, US_bonds_11 (safest) to US_bonds_20."""
    posted = pd.read_csv(data_dir / MONTHLY).dropna(subset=["yyyymm"])
    months = posted["yyyymm"].astype(int).astype(str)
    posted.index = pd.to_datetime(months, format="%Y%m") + pd.offsets.MonthEnd(0)
    return posted[[f"US_bonds_{i}" for i in range(11, 21)]].set_axis(range(1, 11), axis=1)


def hkm_comparison(ours, posted):
    """One row per decile, in percent a month, on the common months."""
    months = ours.index.intersection(posted.dropna().index)
    a, b = 100 * ours.loc[months], 100 * posted.loc[months]
    return pd.DataFrame(
        {
            "correlation": a.corrwith(b),
            "mean": a.mean(),
            "mean_hkm": b.mean(),
            "volatility": a.std(),
            "volatility_hkm": b.std(),
            "months": len(months),
        }
    )


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.options.display.width = 200
    panel = calc.load_bond_panel(
        ["cusip", "date", "ret_vw", "rfret", "mcap_s", "mcap_e", *TABLE_1.index], DATA_DIR
    )
    market = market_excess_return(panel)
    rows = {s: table_1_row(long_short(panel, s), market) for s in TABLE_1.index}
    table = TABLE_1.add_suffix("_paper").join(pd.DataFrame(rows).T)
    table.round(3).to_csv(OUTPUT_DIR / "table_1.csv", index_label="signal")
    print(table.round(2))

    comparison = hkm_comparison(load_portfolios(), load_hkm())
    comparison.round(3).to_csv(OUTPUT_DIR / "hkm_comparison.csv", index_label="decile")
    print(comparison.round(2))


if __name__ == "__main__":
    main()

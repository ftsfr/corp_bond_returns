"""The published files: Table 1 of the paper, the portfolios of HKM, and the format."""

import numpy as np
import pandas as pd
import pytest

from calc_corp_bond_returns import load_bond_panel
from compare_to_papers import (
    MONTHLY,
    TABLE_1,
    hkm_comparison,
    load_hkm,
    long_short,
    market_excess_return,
    table_1_row,
)
from conftest import DATA_DIR


@pytest.fixture(scope="module")
def market(bonds):
    return market_excess_return(bonds)


def assert_matches_table_1(row, signal):
    paper = TABLE_1.loc[signal]
    assert row["months"] == 268
    # The paper rounds to 0.01. The panel is a later release, with 0.02% of returns revised.
    assert row["mean"] == pytest.approx(paper["mean"], abs=0.01)
    assert row["alpha"] == pytest.approx(paper["alpha"], abs=0.015)
    assert row["t"] == pytest.approx(paper["t"], abs=0.03)


def test_published_portfolios_match_table_1(published, market):
    assert_matches_table_1(table_1_row(published[10] - published[1], market), "cs")


@pytest.mark.parametrize("signal", TABLE_1.index.drop("cs"))
def test_the_same_code_matches_the_other_rows_of_table_1(bonds, market, signal):
    assert_matches_table_1(table_1_row(long_short(bonds, signal), market), signal)


def test_published_portfolios_equal_a_second_calculation(bonds, published):
    """By rank instead of quantile, and with the value at the start of the return month."""
    before = bonds[["cusip", "date", "cs"]].dropna()
    before["date"] += pd.offsets.MonthEnd(1)
    count = before.groupby("date")["cs"].transform("size")
    rank = before.groupby("date")["cs"].rank(method="min") - 1
    # The breakpoints of pandas' qcut: a bond on a breakpoint, or tied with one, goes below
    before["decile"] = np.ceil((rank / (count - 1) * 10).round(9)).clip(lower=1).astype(int)
    held = bonds[["cusip", "date", "ret_vw", "mcap_s"]].merge(before).dropna()
    held["gain"] = held["ret_vw"].astype(float) * held["mcap_s"]
    total = held.groupby(["date", "decile"])[["gain", "mcap_s"]].sum()
    second = (total["gain"] / total["mcap_s"]).unstack()
    # Float rounding puts five bond-months that lie on a breakpoint one decile apart
    assert (second - published).abs().max().max() < 5e-4
    assert (second - published).abs().gt(1e-6).sum().sum() <= 10


def test_portfolios_track_those_of_hkm(data, published):
    data(MONTHLY)
    table = hkm_comparison(published, load_hkm(DATA_DIR))
    assert table["months"].iloc[0] == 112  # September 2002 to December 2011
    # The riskiest deciles differ: see "Comparison with the He, Kelly and Manela portfolios"
    assert (table.loc[2:5, "correlation"] > 0.9).all()
    assert (table["correlation"] > 0.65).all()
    assert (table["mean"] - table["mean_hkm"]).loc[1:8].abs().max() < 0.1
    # A shift of one month in either direction would leave almost nothing
    for shift in (-1, 1):
        moved = published.set_axis(published.index + pd.offsets.MonthEnd(shift))
        assert hkm_comparison(moved, load_hkm(DATA_DIR)).loc[1:5, "correlation"].max() < 0.4


def test_risk_rises_with_the_spread(published):
    assert published.std().is_monotonic_increasing
    assert published.mean().is_monotonic_increasing
    assert published[10].std() > 3 * published[1].std()


def test_portfolios_in_the_two_crises(published):
    """Junk loses far more than safe bonds, and recovers when the Fed steps in."""
    for month, loss in [("2008-09-30", -0.2), ("2020-03-31", -0.15)]:
        assert published.loc[month, 10] < loss
        assert published.loc[month, 1] > -0.05
    assert published[10].idxmin() == pd.Timestamp("2008-09-30")  # Lehman, WaMu, AIG
    assert published[10].idxmax() == pd.Timestamp("2008-12-31")  # GMAC becomes a bank
    assert published.loc["2020-04-30", 10] > 0.05  # the Fed says that it will buy bonds
    # In 2022 rates rose. Junk has a shorter duration, so it lost less than the middle.
    year = (1 + published.loc["2022"]).prod() - 1
    assert year[10] > year[6] and year[1:9].max() < 0


def test_every_month_and_decile_is_there(published):
    months = pd.date_range("2002-09-30", published.index.max(), freq="ME")
    assert published.index.equals(months)
    assert list(published.columns) == list(range(1, 11))
    assert published.notna().all().all()
    # Total returns of ten portfolios with hundreds of bonds each, in decimals
    assert published.min().min() > -0.3 and published.max().max() < 0.5


def test_most_returns_are_in_a_portfolio(bonds):
    """A wrong join key or date would drop bonds without an error."""
    before = bonds.loc[bonds["cs"].notna(), ["cusip", "date"]].copy()
    before["date"] += pd.offsets.MonthEnd(1)
    held = bonds[["cusip", "date"]].merge(before).groupby("date").size()
    share = held / bonds.groupby("date").size()
    assert share.mean() == pytest.approx(0.87, abs=0.02)
    assert share.min() > 0.5


def test_bond_file_is_the_panel_without_empty_returns(data):
    file = pd.read_parquet(data("ftsfr_corp_bond_returns.parquet"))
    data("corporate_bond_returns.parquet")
    panel = load_bond_panel(["cusip", "date", "ret_vw"], data_dir=DATA_DIR).dropna()
    assert len(file) == len(panel)
    assert (file["unique_id"].to_numpy() == panel["cusip"].astype(str).to_numpy()).all()
    assert (file["ds"].to_numpy() == panel["date"].to_numpy()).all()
    assert (file["y"].to_numpy() == panel["ret_vw"].to_numpy()).all()


@pytest.mark.parametrize("name", ["corp_bond_returns", "corp_bond_portfolio_returns"])
def test_file_format(data, name):
    df = pd.read_parquet(data(f"ftsfr_{name}.parquet"))
    assert list(df.columns) == ["unique_id", "ds", "y"]
    assert pd.api.types.is_datetime64_any_dtype(df["ds"]) and df["ds"].dt.is_month_end.all()
    assert pd.api.types.is_string_dtype(df["unique_id"])
    assert df.notna().all().all() and np.isfinite(df["y"].astype(float)).all()
    assert not df.duplicated(["unique_id", "ds"]).any()

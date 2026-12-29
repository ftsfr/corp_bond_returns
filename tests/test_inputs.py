"""The bond panel: units, dates, coverage, and what is known about the corporate bond market."""

import pandas as pd
import pytest


def month_number(dates):
    return dates.dt.year * 12 + dates.dt.month


def value_weighted(df):
    df = df.dropna(subset=["ret_vw", "mcap_s"])
    weighted = df["ret_vw"].astype(float) * df["mcap_s"]
    return weighted.groupby(df["date"]).sum() / df.groupby("date")["mcap_s"].sum()


def test_one_row_per_bond_and_month_end(bonds):
    assert not bonds.duplicated(["cusip", "date"]).any()
    assert bonds["date"].dt.is_month_end.all()
    assert (bonds["cusip"].astype(str).str.len() == 9).all()
    months = month_number(bonds["date"].drop_duplicates()).sort_values()
    assert (months.diff().dropna() == 1).all()  # no month is missing


def test_size_of_the_sample_is_that_of_the_paper(bonds):
    """Section 2.3: 269 months to December 2024, 52,656 bonds, 6,790 bonds a month."""
    sample = bonds[bonds["date"] <= "2024-12-31"]
    assert sample["date"].nunique() == 269
    assert sample["cusip"].nunique() == pytest.approx(52_656, rel=0.005)
    assert len(sample) / 269 == pytest.approx(6_790, rel=0.005)


def test_every_month_has_enough_bonds(bonds):
    """TRACE covers the large issues from the start, and nearly all bonds from 2005 on."""
    size = bonds.groupby("date").size()
    assert size.min() > 3_000
    # A month of missing files would show as a fall. Real ones are in December,
    # when fewer bonds trade in the last five business days: -21% in 2002.
    assert size.pct_change().min() > -0.25


def test_a_return_runs_from_one_month_end_to_the_next(bonds):
    month = month_number(bonds["date"])
    assert (month_number(bonds["dt_e"]) == month).all()
    assert (month_number(bonds["dt_s"]) == month - 1).all()


def test_the_signal_is_older_than_the_price_that_starts_the_next_return(bonds):
    """Or an error in that price would be in the sort and in the return (paper, sec. 3)."""
    known = bonds.dropna(subset=["sig_dt"])
    assert (known["sig_dt"] < known["dt_e"]).all()
    assert (month_number(known["sig_dt"]) == month_number(known["date"])).all()
    assert bonds.loc[bonds["sig_dt"].isna(), "cs"].isna().all()


def test_value_at_the_start_is_the_value_at_the_end_of_the_month_before(bonds):
    """So `mcap_e` of the month before is the right weight."""
    before = bonds[["cusip", "date", "mcap_e"]].copy()
    before["date"] += pd.offsets.MonthEnd(1)
    both = bonds[["cusip", "date", "mcap_s"]].merge(before, on=["cusip", "date"]).dropna()
    assert len(both) > 1_700_000
    assert both["mcap_s"].to_numpy() == pytest.approx(both["mcap_e"].to_numpy(), rel=1e-5)


def test_returns_are_decimals_and_within_limited_liability(bonds):
    returns = bonds["ret_vw"].dropna()
    assert returns.min() > -1  # a bondholder cannot lose more than the price
    # A bond that trades at a few cents can multiply, but a typical month is below 2%
    assert returns.max() < 10
    assert (returns > 1).mean() < 0.0005
    assert 0.005 < returns.abs().median() < 0.02
    assert bonds["ret_vw"].isna().mean() < 0.0001


def test_spreads_are_decimals_over_treasury_yields(bonds):
    """Yield minus spread is a Treasury yield of 5 to 10 years, in percent here."""
    base = 100 * (bonds["ytm"] - bonds["cs"]).groupby(bonds["date"]).median()
    assert base["2006-06-30"] == pytest.approx(5.1, abs=0.3)
    assert base["2020-08-31"] == pytest.approx(0.4, abs=0.3)  # the lowest yields on record
    assert base["2023-10-31"] == pytest.approx(4.9, abs=0.3)  # the peak of that cycle
    assert (bonds["cs"] < 0).sum() / bonds["cs"].count() < 0.001


def test_spreads_follow_the_credit_cycle(bonds):
    spread = 1e4 * bonds.groupby("date")["cs"].median()
    assert spread.idxmax() == pd.Timestamp("2008-11-30")  # the widest month-end of the crisis
    assert spread["2008-11-30"] > 500
    assert spread["2020-03-31"] > 2 * spread["2020-02-29"]  # COVID
    assert spread["2021-06-30"] < 110 and spread["2025-01-31"] < 110
    by_grade = bonds.groupby("spc_rat")["cs"].median()  # 1 = investment grade, 11 = below
    assert by_grade[11] > 3 * by_grade[1]


# Calendar-year returns (%) of the Bloomberg US Corporate and the ICE BofA US High Yield
# indices. They come from dealer quotes for other sets of bonds, so the match is not exact.
INDEX_RETURNS = {
    1: {2013: -1.5, 2014: 7.5, 2017: 6.4, 2018: -2.5, 2019: 14.5, 2020: 9.9, 2021: -1.0,
        2022: -15.8, 2023: 8.5, 2024: 2.1},
    11: {2008: -26.4, 2009: 57.5, 2010: 15.2, 2013: 7.4, 2015: -4.6, 2016: 17.5, 2018: -2.3,
         2019: 14.4, 2022: -11.2, 2023: 13.5, 2024: 8.2},
}  # fmt: skip


@pytest.mark.parametrize("grade", [1, 11], ids=["investment grade", "high yield"])
def test_market_returns_are_close_to_the_bond_indices(bonds, grade):
    # The grade at the start of the month: a downgrade comes with a loss
    before = bonds[["cusip", "date"]].assign(grade=bonds["spc_rat"])
    before["date"] += pd.offsets.MonthEnd(1)
    held = bonds[["cusip", "date", "ret_vw", "mcap_s"]].merge(before, on=["cusip", "date"])
    monthly = value_weighted(held[held["grade"] == grade])
    yearly = 100 * ((1 + monthly).groupby(monthly.index.year).prod() - 1)
    index = pd.Series(INDEX_RETURNS[grade])
    gap = (yearly.loc[index.index] - index).abs()
    assert gap.max() < 4 and gap.mean() < 1.5


def test_defaults_are_in_the_returns(bonds):
    """Issuers by the first six digits of the CUSIP, and the median return of their bonds."""
    issuer = bonds["cusip"].astype(str).str[:6]

    def median_return(prefix, month):
        rows = (issuer == prefix) & (bonds["date"] == month)
        return bonds.loc[rows, "ret_vw"].median()

    assert median_return("524908", "2008-09-30") < -0.8  # Lehman Brothers, September 15
    assert median_return("428040", "2020-04-30") < -0.5  # Hertz, a missed lease payment
    assert median_return("694308", "2019-01-31") < -0.04  # PG&E, bankruptcy filing
    default = bonds[bonds["ret_type"] == "default_evnt"]
    year = default.groupby(default["date"].dt.year).size()
    assert set(year.nlargest(4).index) == {2002, 2008, 2009, 2020}  # the default waves

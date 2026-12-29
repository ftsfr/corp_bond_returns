"""Timing of the credit spread sort, checked on synthetic bonds."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from calc_corp_bond_returns import (  # noqa: E402
    assign_cs_deciles,
    attach_prior_month_sort,
    calc_value_weighted_decile_returns,
)

MONTHS = pd.date_range("2020-01-31", periods=4, freq="ME")
N_BONDS = 40


@pytest.fixture
def panel():
    """Forty bonds over four months, with spreads that reshuffle every month."""
    rng = np.random.default_rng(0)
    frames = [
        pd.DataFrame(
            {
                "cusip": [f"BOND{i:05d}" for i in range(N_BONDS)],
                "date": month,
                "cs": rng.permutation(np.arange(1, N_BONDS + 1) / 1000),
                "mcap_e": rng.uniform(100, 1000, N_BONDS),
                "ret_vw": rng.normal(0.005, 0.02, N_BONDS),
            }
        )
        for month in MONTHS
    ]
    return pd.concat(frames, ignore_index=True)


def portfolios(panel):
    return calc_value_weighted_decile_returns(attach_prior_month_sort(panel))


@pytest.mark.parametrize("column", ["cs", "mcap_e"])
def test_return_does_not_depend_on_the_same_month_signal(panel, column):
    changed = panel.copy()
    in_month = changed["date"] == MONTHS[2]
    changed.loc[in_month, column] = changed.loc[in_month, column].to_numpy()[::-1]

    before, after = portfolios(panel), portfolios(changed)

    pd.testing.assert_series_equal(before.loc[MONTHS[2]], after.loc[MONTHS[2]])
    # The next month does use it
    assert not np.allclose(before.loc[MONTHS[3]], after.loc[MONTHS[3]])


def test_deciles_and_weights_come_from_the_month_before(panel):
    result = portfolios(panel)
    formation = panel[panel["date"] == MONTHS[0]].set_index("cusip")
    holding = panel[panel["date"] == MONTHS[1]].set_index("cusip")
    ranked = formation["cs"].sort_values().index

    for decile in range(1, 11):
        members = ranked[4 * (decile - 1) : 4 * decile]
        expected = np.average(
            holding.loc[members, "ret_vw"], weights=formation.loc[members, "mcap_e"]
        )
        assert result.loc[MONTHS[1], decile] == pytest.approx(expected)


def test_a_missing_month_is_not_bridged_with_a_stale_spread(panel):
    bond = "BOND00003"
    gap = (panel["cusip"] == bond) & (panel["date"] == MONTHS[1])
    sorted_bonds = attach_prior_month_sort(panel[~gap])

    dates = sorted_bonds.loc[sorted_bonds["cusip"] == bond, "date"]
    assert list(dates) == [MONTHS[3]]


def test_breakpoints_include_bonds_without_a_return_next_month(panel):
    leaves = (panel["cusip"] == "BOND00003") & (panel["date"] == MONTHS[1])
    full = attach_prior_month_sort(panel)
    fewer = attach_prior_month_sort(panel[~leaves])

    def in_month(df):
        return df[df["date"] == MONTHS[1]].set_index("cusip")["cs_decile"]

    pd.testing.assert_series_equal(
        in_month(full).drop("BOND00003"), in_month(fewer), check_names=False
    )


def test_labels_run_from_lowest_to_highest_spread(panel):
    deciled = assign_cs_deciles(panel)
    means = deciled.groupby("cs_decile")["cs"].mean()
    assert means.is_monotonic_increasing

    result = portfolios(panel)
    assert [str(label) for label in result.columns] == [f"{i}.0" for i in range(1, 11)]
    assert list(result.index) == list(MONTHS[1:])


def test_a_default_counts_in_full(panel):
    """No return is cut or dropped, whatever its size."""
    bond = "BOND00003"
    crash = panel.copy()
    row = (crash["cusip"] == bond) & (crash["date"] == MONTHS[1])
    crash.loc[row, "ret_vw"] = -0.99
    formation = attach_prior_month_sort(crash).query("date == @MONTHS[1]").set_index("cusip")
    members = formation[formation["cs_decile"] == formation.loc[bond, "cs_decile"]]
    expected = np.average(members["ret_vw"], weights=members["weight"])
    result = portfolios(crash).loc[MONTHS[1], members["cs_decile"].iloc[0]]
    assert members.loc[bond, "ret_vw"] == -0.99
    assert result == pytest.approx(expected)

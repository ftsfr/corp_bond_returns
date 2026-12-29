"""Shared helpers. Tests that need the data skip when the files are not there."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "_data"
sys.path.insert(0, str(ROOT / "src"))

COLUMNS = [
    "cusip", "date", "ret_vw", "ret_type", "rfret", "tret", "cs", "ytm", "bbtm", "dcs6",
    "val_ipr", "val_hz", "str", "mcap_s", "mcap_e", "fce_val", "spc_rat", "sig_dt", "dt_s", "dt_e",
]  # fmt: skip


@pytest.fixture(scope="session")
def data():
    """Path of a file in _data. The test is skipped if it has not been built."""

    def path(name):
        file = DATA_DIR / name
        if not file.exists():
            pytest.skip(f"needs _data/{name}: run `uv run doit` first")
        return file

    return path


@pytest.fixture(scope="session")
def bonds(data):
    """The bond panel. Do not change it in a test: all tests share it."""
    from calc_corp_bond_returns import load_bond_panel

    data("corporate_bond_returns.parquet")
    return load_bond_panel(COLUMNS, data_dir=DATA_DIR)


@pytest.fixture(scope="session")
def published(data):
    """The published portfolios, months in rows and deciles in columns."""
    from compare_to_papers import load_portfolios

    data("ftsfr_corp_bond_portfolio_returns.parquet")
    return load_portfolios(DATA_DIR)

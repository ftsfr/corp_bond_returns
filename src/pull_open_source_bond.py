"""
Pull the monthly corporate bond panel of Dickerson, Robotti and Rossetti (2026).

The authors publish a new release once a year. To move to another one, change RELEASE,
URL, SHA256 and PANEL: https://openbondassetpricing.com/data/
"""

import hashlib
import zipfile
from pathlib import Path

import pandas as pd
import requests

import chartbook

BASE_DIR = chartbook.env.get_project_root()
DATA_DIR = BASE_DIR / "_data"

RELEASE = "2026"
URL = (
    "https://github.com/Alexander-M-Dickerson/osbap-site/releases/download/"
    "data-2026/osbap_main_data_2026.zip"
)
SHA256 = "bfcd509a923d34950318732171f571dbd202b05778048ce67121e5cf53c1e96f"
PANEL = "main_panel_2026.parquet"
FILENAME = "corporate_bond_returns.parquet"


def download(url, path, sha256):
    """Save the file, and check that it is the one that was published."""
    digest = hashlib.sha256()
    with requests.get(url, stream=True, timeout=60) as response:
        response.raise_for_status()
        with open(path, "wb") as f:
            for chunk in response.iter_content(chunk_size=2**20):
                f.write(chunk)
                digest.update(chunk)
    if digest.hexdigest() != sha256:
        raise ValueError(f"{path.name} is not the file of the {RELEASE} release")


def pull_bond_panel(data_dir=DATA_DIR):
    """Download the release (1.3 GB) and put the panel, and its README if any, in `data_dir`."""
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    archive = data_dir / "osbap_main_data.zip"
    try:
        print(f"Downloading {URL}", flush=True)
        download(URL, archive, SHA256)
        extract(archive, data_dir)
    finally:
        archive.unlink(missing_ok=True)


def extract(archive, data_dir):
    with zipfile.ZipFile(archive) as z:
        by_name = {Path(name).name: name for name in z.namelist()}
        if PANEL not in by_name:
            raise ValueError(f"{PANEL} is not in the archive. It has {sorted(by_name)}")
        # Under another name first, so that a broken extraction never looks like the panel
        partial = data_dir / f"{FILENAME}.partial"
        for name, target in [(PANEL, partial), ("README.txt", data_dir / "corporate_bond_returns_README.txt")]:
            if name in by_name:
                with z.open(by_name[name]) as source, open(target, "wb") as f:
                    while chunk := source.read(2**24):
                        f.write(chunk)
        partial.replace(data_dir / FILENAME)


def load_corporate_bond_returns(data_dir=DATA_DIR):
    return pd.read_parquet(Path(data_dir) / FILENAME)


if __name__ == "__main__":
    pull_bond_panel()

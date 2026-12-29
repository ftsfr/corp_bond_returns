"""
Download the test assets that He, Kelly, and Manela (2017) post.

compare_to_papers.py compares our portfolios with their ten corporate bond portfolios.
"""

import zipfile
from io import BytesIO

import requests

import chartbook

BASE_DIR = chartbook.env.get_project_root()
DATA_DIR = BASE_DIR / "_data"
URL = "https://asafmanela.github.io/papers/hkm/intermediarycapitalrisk/He_Kelly_Manela_Factors.zip"
MONTHLY = "He_Kelly_Manela_Factors_And_Test_Assets_monthly.csv"


def pull_he_kelly_manela(data_dir=DATA_DIR):
    """Save the monthly file of factors and test assets."""
    response = requests.get(URL, timeout=300)
    response.raise_for_status()
    with zipfile.ZipFile(BytesIO(response.content)) as archive:
        (data_dir / MONTHLY).write_bytes(archive.read(MONTHLY))


if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    pull_he_kelly_manela()
    print(f">> Saved {MONTHLY}")

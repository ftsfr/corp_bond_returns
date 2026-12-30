# Corporate Bond Returns

Monthly total returns of US corporate bonds, and of ten portfolios sorted on credit spread, from 2002 to November 2025.

**Replication.** It replicates the credit spread result in Table 1, Panel A of Dickerson, Robotti and Rossetti (2026): 0.96% a month between deciles 10 and 1, with a t-statistic of 2.52, the same as published (see the [replication notes](docs_src/replication_notes.md#check-against-the-published-result)).

## What you get

| File in `_data/` | Content |
|---|---|
| `ftsfr_corp_bond_portfolio_returns.parquet` | Ten portfolios, from 1 (lowest credit spread, safest) to 10 (highest) |
| `ftsfr_corp_bond_returns.parquet` | One series for each of 55,422 bonds; `unique_id` is the CUSIP |

Columns: `unique_id`, `ds` (last day of the month) and `y` (return, as a decimal).

## Quickstart

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). No account is required.

```bash
uv tool install chartbook-cli  # once, for every project
git clone https://github.com/ftsfr/corp_bond_returns.git
cd corp_bond_returns
uv run doit
```

The files are written to `_data/`, and a site with charts and documentation to `docs/index.html`.

The download is 1.3 GB.

### Check that your data match ours

To match the data used on the current version of the FTSFR website, run:

```bash
uv run chartbook lock --check
```

It compares your files with the hashes in `chartbook.lock`. They match if every line has a ✓: `exact match`, or
`rows match through <date>` if your pull has newer rows. A ✗ names the dates that differ, for example because the source
has revised its data.

## Before you use the data

- **Returns are total returns,** not in excess of the Treasury bill.
- **Default returns are included,** and nothing is filtered or winsorized.
- **A bond without a credit spread at the end of the month before is in no portfolio.** About 87% of the bond returns are in one.
- **These portfolios differ from those of He, Kelly and Manela** in the riskiest deciles, probably because theirs drop large returns that reverse the next month.

## Method

At the end of each month, bonds are sorted into ten groups on their credit spread and weighted by market value. The return is that of the following month.

## Data sources

- **[OpenBondAssetPricing.com](https://openbondassetpricing.com/), release 2026:** a bond panel built from TRACE and Mergent FISD. Its authors ask users to cite Dickerson, Robotti, and Rossetti (2026).

## References

- Dickerson, A., C. Robotti, and G. Rossetti (2026). "The Corporate Bond Factor Replication Crisis." [arXiv 2604.07880](https://arxiv.org/abs/2604.07880).
- He, Z., B. Kelly, and A. Manela (2017). "Intermediary Asset Pricing: New Evidence from Many Asset Classes." *Journal of Financial Economics* 126(1), 1-35.
- Nozawa, Y. (2017). "What Drives the Cross-Section of Credit Spreads?: A Variance Decomposition Approach." *Journal of Finance*.

## More

- [Documentation of each file](docs_src/dataframes/): what it holds and how it is computed
- [Replication notes](docs_src/replication_notes.md): the method in detail, comparisons with the papers, and limits of the data
- [Changelog](CHANGELOG.md): changes to the data

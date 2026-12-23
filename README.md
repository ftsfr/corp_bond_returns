# Corporate Bond Returns Pipeline

This pipeline downloads and processes corporate bond returns from OpenBondAssetPricing.com.

## Data Source

- [OpenBondAssetPricing.com](https://openbondassetpricing.com/) - a panel of corporate bond returns and signals built from TRACE and Mergent FISD. Its price-based signals, such as the credit spread, are adjusted for market microstructure noise (MMN). Its returns are ordinary month-end returns. The authors publish a new release once a year. This pipeline uses release 2026, published in September 2026, and checks the file against its published hash. Compared with the release of January 2026, it has eight more months, and 0.02% of the earlier returns are revised.

## Outputs

- `ftsfr_corp_bond_returns.parquet`: Monthly total return of each corporate bond
- `ftsfr_corp_bond_portfolio_returns.parquet`: Portfolio returns by credit spread decile
- `corporate_bond_returns.parquet`: The bond panel as downloaded

## Usage

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/). On the first run it installs Python and every
   package, at the versions in `uv.lock`

2. Run the pipeline:
   ```bash
   uv run doit
   ```

3. View the generated documentation in `docs/index.html`

## Data Coverage

- Time period: August 2002 - November 2025 for bonds, September 2002 - November 2025 for portfolios
- Frequency: Monthly
- Granularity: Individual bonds and credit spread-sorted portfolios
- Returns are total returns as decimals, not in excess of the Treasury bill

## Portfolio Construction

Bonds are sorted into 10 deciles based on credit spread:
- Decile 1: Lowest credit spread (safest bonds)
- Decile 10: Highest credit spread (riskiest bonds)

For the return of month t, the deciles are formed at the end of month t-1 from every bond that has a credit spread then. The weights are the bonds' market values at the end of month t-1. The panel has a row, and so a credit spread, only for months in which the bond has a return. A bond with no row or no spread in month t-1 is left out of month t, even if it traded at the end of month t-1; its older spread is not carried forward. About 87% of the bond returns enter a portfolio. No returns are filtered or winsorized, and default returns are included.

He, Kelly and Manela (HKM, 2017, p. 9) use "ten portfolios sorted on yield spreads from Nozawa (2017)" and give no further detail. We did not find the construction in the 2014 and 2016 drafts of Nozawa's paper. The timing and the weights here are those of Dickerson, Robotti and Rossetti (2026, sec. 3), who built the panel.

### Check against the published result

| Decile 10 minus decile 1, September 2002 - December 2024 | % per month | t-statistic |
|---|---|---|
| This pipeline | 0.96 | 2.52 |
| Dickerson, Robotti and Rossetti (2026), Table 1, Panel A, `cs`, adjusted signal | 0.96 | 2.52 |

### Correction, December 2026

Until December 2026 the bonds were sorted on the credit spread, and weighted by the market value, at the end of the *same* month as the return. This is look-ahead. A bond that lost value during the month had a wider spread at the end of it, so losses were pushed into the high deciles. It also had a smaller weight, which hid part of the effect. About a third of the bond-months were in a different decile. The dataset of individual bond returns was not affected.

| Mean return, % per month, September 2002 - December 2024 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 10 minus 1 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Before | 0.34 | 0.41 | 0.46 | 0.48 | 0.49 | 0.56 | 0.58 | 0.63 | 0.75 | 0.70 | 0.36 |
| Now | 0.26 | 0.29 | 0.33 | 0.38 | 0.41 | 0.42 | 0.48 | 0.52 | 0.69 | 1.22 | 0.96 |

The portfolios now start in September 2002 instead of August 2002.

### Comparison with the He, Kelly and Manela portfolios

Correlation with the ten corporate bond portfolios that HKM post (`US_bonds_11` to `US_bonds_20`), September 2002 - December 2011, 112 months:

| Decile | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Before | 0.83 | 0.92 | 0.95 | 0.91 | 0.89 | 0.82 | 0.86 | 0.90 | 0.72 | 0.86 |
| Now | 0.84 | 0.94 | 0.97 | 0.95 | 0.92 | 0.87 | 0.83 | 0.83 | 0.80 | 0.70 |
| Now, with Nozawa's bounce-back filter (not used) | 0.84 | 0.95 | 0.97 | 0.95 | 0.92 | 0.86 | 0.86 | 0.89 | 0.90 | 0.91 |

The correction lowers the correlation of deciles 7, 8 and 10. It was made because the old timing was wrong, not to fit this benchmark better.

Applying a filter in Nozawa's paper closes most of the gap in decile 10, which suggests that the HKM portfolios used it. When two adjacent monthly returns of a bond multiply to less than -0.04, the filter removes both. This drops large losses that are followed by large gains, such as those of distressed bonds in 2008 and 2009. With the filter, the mean return of decile 10 over these months falls from 1.95% to 1.38%, against 1.34% for HKM. We do not use it. It needs the return of the following month, so no investor could have applied it, and Dickerson, Robotti and Rossetti (2026, sec. 4) show that filtering returns after the fact can bias bond premia.

### Alternatives, not used

Decile 10 minus decile 1, September 2002 - December 2024, with one choice changed at a time:

| Choice | % per month | t-statistic |
|---|---|---|
| As built | 0.96 | 2.52 |
| Sort on the average spread over 12 months, skipping the latest month (`cs_mu12_1`) | 0.75 | 2.20 |
| Equal weights | 1.27 | 2.58 |
| Returns from the first trade of the month (`ret_vw_bgn`), which can be earned after seeing the signal | 0.83 | 2.48 |
| Without Rule 144A bonds | 0.96 | 2.50 |
| Without non-US issuers | 0.96 | 2.47 |

The 12-month average, with one more month between the signal and the return, is the method of Dickerson, Mueller and Robotti (2023, sec. 3.3), who follow Elkamhi, Jo and Nozawa (2023). HKM do not mention averaging, so we sort on the spread itself.

The t-statistics are Newey-West with 4 lags. The figures in this section were computed once, from the panel released in January 2026; the build does not repeat them. With release 2026, the first table above and the "Now" rows of the next two stay the same at the precision shown.

## Tests

`uv run python -m pytest tests` checks the timing on synthetic bonds. It needs no data.

## Academic References

### Primary Papers

- **He, Kelly, and Manela (2017)** - "Intermediary Asset Pricing: New Evidence from Many Asset Classes"
  - Journal of Financial Economics
  - Corporate bonds as test assets for intermediary capital factor

- **Dickerson, Mueller, and Robotti (2023)** - "Priced Risk in Corporate Bonds"
  - Critical examination of corporate bond factor models

- **Dickerson, Robotti, and Rossetti (2026)** - "The Corporate Bond Factor Replication Crisis" ([arXiv 2604.07880](https://arxiv.org/abs/2604.07880))
  - Documents the bond panel. The source asks users of the data to cite it

- **Nozawa (2017)** - "What Drives the Cross-Section of Credit Spreads?: A Variance Decomposition Approach"
  - Journal of Finance
  - Source of the corporate bond portfolios of He, Kelly, and Manela

### Key Findings

- Intermediary capital shocks explain cross-sectional variation in corporate bond returns
- Credit spread-sorted portfolios capture systematic risk in corporate bonds

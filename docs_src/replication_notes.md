# Replication notes: corporate bond returns

The method in detail, comparisons with the papers, and limits of the data. For how to get the data, see the [README](../README.md).

## The bond panel

- [OpenBondAssetPricing.com](https://openbondassetpricing.com/) - a panel of corporate bond returns and signals built from TRACE and Mergent FISD. Its price-based signals, such as the credit spread, are adjusted for market microstructure noise (MMN). Its returns are ordinary month-end returns. The authors publish a new release once a year. This pipeline uses release 2026, published in September 2026, and checks the file against its published hash. Compared with the release of January 2026, it has eight more months, and 0.02% of the earlier returns are revised.

### Returns of defaulted bonds

The authors of the panel count a bond as in default when its rating is D at S&P or at Moody's (their Appendix A.5). With $P$ the clean price, $AI$ the accrued interest and $C$ the coupon:

- In the month in which the bond enters default (1,530 rows), there is no coupon and the accrued interest is lost: $y_t = P_t / (P_{t-1} + AI_{t-1}) - 1$.
- In later months (5,575 rows), the return uses clean prices only, $y_t = P_t / P_{t-1} - 1$. It is capped at the ordinary return, $(P_t + AI_t + C_t) / (P_{t-1} + AI_{t-1}) - 1$.

### Timing of the credit spread

The spread of a month comes from a trade 1 to 10 business days before the month-end price (one day for the median bond). The market value of a bond is its price with accrued interest times the amount outstanding.

## Portfolio Construction

Bonds are sorted into 10 deciles based on credit spread:
- Decile 1: Lowest credit spread (safest bonds)
- Decile 10: Highest credit spread (riskiest bonds)

For the return of month t, the deciles are formed at the end of month t-1 from every bond that has a credit spread then. The weights are the bonds' market values at the end of month t-1. The panel has a row, and so a credit spread, only for months in which the bond has a return. A bond with no row or no spread in month t-1 is left out of month t, even if it traded at the end of month t-1; its older spread is not carried forward. About 87% of the bond returns enter a portfolio. No returns are filtered or winsorized, and default returns are included.

He, Kelly and Manela (HKM, 2017, p. 9) use "ten portfolios sorted on yield spreads from Nozawa (2017)" and give no further detail. We did not find the construction in the 2014 and 2016 drafts of Nozawa's paper. The timing and the weights here are those of Dickerson, Robotti and Rossetti (2026, sec. 3), who built the panel.

### Check against the published result

Decile 10 minus decile 1, September 2002 - December 2024, against Table 1, Panel A of Dickerson, Robotti and Rossetti (2026), adjusted signal. The dataset is the `cs` row. The other six signals of the table go through the same code, as a check of the code. Alpha is on the bond market. `src/compare_to_papers.py` writes this table to `_output/table_1.csv`.

| Signal | % per month | paper | t-statistic | paper | alpha | paper |
|---|---|---|---|---|---|---|
| `cs`, credit spread | 0.96 | 0.96 | 2.52 | 2.52 | 0.50 | 0.50 |
| `ytm`, yield | 1.05 | 1.05 | 2.63 | 2.63 | 0.54 | 0.54 |
| `bbtm`, book to market | 0.75 | 0.75 | 1.79 | 1.80 | 0.35 | 0.35 |
| `dcs6`, change of the spread | -0.50 | -0.50 | -2.52 | -2.52 | -0.29 | -0.29 |
| `val_ipr`, value | 0.51 | 0.51 | 2.69 | 2.68 | 0.31 | 0.31 |
| `val_hz`, value | 0.45 | 0.45 | 2.29 | 2.29 | 0.12 | 0.12 |
| `str`, short-term reversal | -0.09 | -0.09 | -0.53 | -0.51 | 0.11 | 0.12 |

The panel also has the size that the paper gives (sec. 2.3): 269 months to December 2024, 52,681 bonds against 52,656, and 6,793 bonds a month against 6,790.

### Comparison with the He, Kelly and Manela portfolios

Correlation with the ten corporate bond portfolios that HKM post (`US_bonds_11` to `US_bonds_20`), September 2002 - December 2011, 112 months:

| Decile | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| This pipeline | 0.84 | 0.94 | 0.97 | 0.95 | 0.92 | 0.87 | 0.83 | 0.83 | 0.80 | 0.70 |
| With Nozawa's bounce-back filter (not used) | 0.84 | 0.95 | 0.97 | 0.95 | 0.92 | 0.86 | 0.86 | 0.89 | 0.90 | 0.91 |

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

The t-statistics are Newey-West with 4 lags. The table of alternatives and the bounce-back row were computed once, from the panel released in January 2026; the build does not repeat them. The build does repeat the comparisons with the published result and with the He, Kelly and Manela portfolios.

## Bonds that leave the panel

A month has a return only if the bond trades in the last five business days of that month and of the month before. A bond that is sorted into a portfolio and then does not trade is dropped from that month, without a loss. This is the rule of the authors of the panel, not ours. About 9% of the bonds in decile 10 (4.4% by value) have no return in the month after the sort, much as in the other deciles (3.5 to 4.7% by value).

It can hide a loss. The bonds of SVB Financial are in the panel until February 2023 and have no row for March, the month in which the bank failed. When a bond of decile 10 comes back after a gap, its price is 3% higher on average (median 1%), so we see no sign that the gaps hide losses in general. About a third of the bonds that leave decile 10 this way never come back, and for them we cannot tell.

## Tests

`uv run pytest` checks three things. Tests that need the data are skipped if the files in `_data/` are missing.

- **The code** (`test_calc_corp_bond_returns.py`, `test_pull.py`): made-up bonds with known answers, and the timing of the sort.
- **The input** (`test_inputs.py`): one row per bond and month, units, the size of the sample in the paper, that the signal is older than the price that starts the next return, the credit cycle, yearly returns next to the bond indices, and defaults such as Lehman Brothers and Hertz.
- **The output** (`test_outputs.py`): all seven rows of the table above, a second calculation of the ten portfolios, the correlations with the He, Kelly and Manela portfolios, and the crises of 2008 and 2020.

## Papers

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

Monthly total returns of ten portfolios of US corporate bonds sorted on credit spread, September 2002 to November 2025. The bond data are from [Open Bond Asset Pricing](https://openbondassetpricing.com/), release 2026: the panel that Dickerson, Robotti, and Rossetti (2026) compute from TRACE transactions. The portfolios are ours.

## Columns

One row is one portfolio in one month.

| Column | Description |
|---|---|
| `unique_id` | Decile of credit spread, as text: `1.0` (lowest spread, safest) to `10.0` (highest spread, riskiest) |
| `ds` | Last day of the month |
| `y` | Total return over the month, weighted by market value, as a decimal |

## Before you use it

- **Returns are raw,** not in excess of the Treasury bill.
- **Defaults are included, and nothing is winsorized.**
- **A bond that does not trade is left out, without a loss.** This concerns about 9% of the bonds in decile 10, or 4.4% by value.
- **The return starts at a past transaction price,** which an investor may not get. Starting at the first trade of the month lowers decile 10 minus decile 1 from 0.96% to 0.83% a month.
- **The riskiest deciles differ from those of He, Kelly, and Manela (2017),** probably because theirs drop large returns that reverse in the next month.

## How it is built

**Data.** The credit spread is the yield of the bond minus the Treasury yield of the same maturity. The documentation of `ftsfr_corp_bond_returns` has the returns and the filters.

**Sort.** At the end of month $t-1$, all bonds with a credit spread go into ten groups of equal number. We leave out no bond for its rating, size or maturity. A bond without a spread in month $t-1$ is in no portfolio in month $t$, and about 87% of the bond returns are in one.

**Return.** With $r_{i,t}$ the return of bond $i$ from the end of month $t-1$ to the end of month $t$, and $V_{i,t-1}$ its market value at the start:

$$
y_{k,t} = \frac{\sum_{i \in k} V_{i,t-1}\, r_{i,t}}{\sum_{i \in k} V_{i,t-1}}
$$

The sums run over the bonds of decile $k$ that have a return in month $t$.

**Timing.** The decile and the weight are known before the return starts, so the sort has no look-ahead. The spread is at least one business day older than the price that starts the return. An error in that price then does not enter both the sort and the return.

## How close it is to the paper

Decile 10 minus decile 1 earns 0.96% a month with a t-statistic of 2.52 (September 2002 to December 2024), the same as in Table 1 of Dickerson, Robotti, and Rossetti. The [replication notes](../replication_notes.md) have the full comparison, also with the portfolios of He, Kelly, and Manela.

## References

- Dickerson, A., C. Robotti, and G. Rossetti (2026). "The Corporate Bond Factor Replication Crisis." [arXiv 2604.07880](https://arxiv.org/abs/2604.07880). The authors ask users of the data to cite it.
- He, Z., B. Kelly, and A. Manela (2017). "Intermediary Asset Pricing: New Evidence from Many Asset Classes." *Journal of Financial Economics* 126(1), 1-35.

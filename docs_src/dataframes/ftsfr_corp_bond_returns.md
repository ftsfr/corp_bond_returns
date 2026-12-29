Monthly total returns of 55,422 US corporate bonds, August 2002 to November 2025. They are taken ready-made from [Open Bond Asset Pricing](https://openbondassetpricing.com/), release 2026: the bond panel that Dickerson, Robotti, and Rossetti (2026) compute from TRACE transactions. We change no value.

## Columns

One row is one bond in one month.

| Column | Description |
|---|---|
| `unique_id` | Nine-character CUSIP of the bond |
| `ds` | Last day of the month |
| `y` | Total return over the month, as a decimal: price change, accrued interest and coupons |

## Before you use it

- **Returns are raw,** not in excess of the Treasury bill.
- **Defaults are included, and nothing is winsorized.** Returns go from -99.8% to 900%.
- **A missing month is not a zero return.** It means that the bond did not trade near both month ends. A gap can hide a loss: the bonds of SVB Financial have no row for March 2023, when the bank failed.
- **Prices contain noise,** and the returns are not adjusted for it. A signal computed from the price that starts a return is correlated with that return by construction.

## How it is built

The authors of the panel do all of this. We only drop the 53 rows without a return.

**Data.** Bond transactions from TRACE, including Rule 144A bonds from June 2014, and bond descriptions from Mergent FISD.

**Filters.** They leave out:

- bonds that are not in US dollars, have a floating rate, are convertible or are backed by assets
- bonds with an original maturity below one year
- cancelled, corrected, reversed and double transactions, and prices that look like recording errors

**Price.** The price of a day is the average over its transactions, weighted by volume. The month-end price is that of the last day with a trade among the last five business days of the month.

**Return.** With $P_t$ the clean month-end price, $AI_t$ the accrued interest and $C_t$ the coupon paid in month $t$, if any:

$$
y_t = \frac{P_t + AI_t + C_t}{P_{t-1} + AI_{t-1}} - 1
$$

**Default.** When a bond defaults, coupons stop and the accrued interest is lost. Its returns after that are computed from clean prices.

## How close it is to the source

The values are those of the panel, which has the size that the authors report. The [replication notes](../replication_notes.md) have the comparison, the equations for defaulted bonds, and more on the bonds that leave the panel.

## Reference

Dickerson, A., C. Robotti, and G. Rossetti (2026). "The Corporate Bond Factor Replication Crisis." [arXiv 2604.07880](https://arxiv.org/abs/2604.07880). The authors ask users of the data to cite it.

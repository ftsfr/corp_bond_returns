# %% [markdown]
# # Corporate Bond Returns Summary

# %%
import sys
sys.path.insert(0, "./src")

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

import chartbook

BASE_DIR = chartbook.env.get_project_root()
DATA_DIR = BASE_DIR / "_data"

# %% [markdown]
# ## Data Overview
#
# This pipeline produces two monthly datasets from the bond panel posted at
# [openbondassetpricing.com](https://openbondassetpricing.com/):
#
# - the total return of each corporate bond, 2002-08 to 2025-03;
# - the returns of ten portfolios of these bonds sorted on credit spread, 2002-09 to 2025-01.
#
# ### What the source supplies
#
# Dickerson, Robotti and Rossetti (2026, [arXiv 2604.07880](https://arxiv.org/abs/2604.07880))
# build the panel from TRACE transactions and Mergent FISD:
#
# - US dollar, fixed-rate, non-convertible, non-asset-backed bonds, callable ones included.
#   Rule 144A bonds enter in June 2014.
# - Errors in the transaction prices are corrected or removed. A month-end price is the last
#   daily price in the last five business days of the month, and a return needs one in both months.
# - Returns are total returns (price change, accrued interest and coupons), not in excess of
#   the Treasury bill. Bonds stay in the panel through default.
# - Price-based signals such as the credit spread use a price at least one business day older than
#   the month-end price. This is their adjustment for market microstructure noise (MMN). It
#   applies to the signals only: the returns are ordinary month-end returns.
#
# ### What this pipeline does
#
# It sorts and weights the bonds, and filters nothing. He, Kelly and Manela (2017) use ten
# portfolios sorted on yield spreads from Nozawa (2017). Nozawa also drops bonds priced above
# the matching Treasury bond, and drops two adjacent monthly returns when their product is below
# -0.04. The second filter needs the return of the following month, which an investor does not
# have, so it is not applied here. The README gives its effect.
#
# ### Portfolio Construction
#
# At the end of month $t-1$, all bonds with a credit spread are sorted into ten deciles. The
# portfolio return in month $t$ is
#
# $$r_{p,t} = \frac{\sum_{i \in p_{t-1}} V_{i,t-1} \, r_{i,t}}{\sum_{i \in p_{t-1}} V_{i,t-1}}$$
#
# where $V_{i,t-1}$ is the bond's market value (dirty price times amount outstanding) at the end
# of month $t-1$. The sum is over the bonds that have a return in month $t$.

# %% [markdown]
# ## Individual Bond Returns

# %%
df_bonds = pd.read_parquet(DATA_DIR / "ftsfr_corp_bond_returns.parquet")
print(f"Shape: {df_bonds.shape}")
print(f"Columns: {df_bonds.columns.tolist()}")
print(f"\nDate range: {df_bonds['ds'].min()} to {df_bonds['ds'].max()}")
print(f"Number of unique bonds: {df_bonds['unique_id'].nunique()}")

# %%
df_bonds.describe()

# %% [markdown]
# ## Portfolio Returns by Credit Spread Decile

# %%
df_portfolio = pd.read_parquet(DATA_DIR / "ftsfr_corp_bond_portfolio_returns.parquet")
print(f"Shape: {df_portfolio.shape}")
print(f"Columns: {df_portfolio.columns.tolist()}")
print(f"\nDate range: {df_portfolio['ds'].min()} to {df_portfolio['ds'].max()}")
deciles = sorted(df_portfolio["unique_id"].unique(), key=float)
print(f"Credit spread deciles: {deciles}")

# %%
# Summary statistics by decile
portfolio_stats = df_portfolio.groupby("unique_id")["y"].agg(
    ["count", "mean", "std", "min", "max"]
)
portfolio_stats.columns = ["Count", "Mean", "Std", "Min", "Max"]
portfolio_stats.loc[deciles]

# %% [markdown]
# ### Check against the published result
#
# Dickerson, Robotti and Rossetti (2026, Table 1, Panel A) report 0.96% a month for decile 10
# minus decile 1, sorted on the gap-adjusted credit spread, from 2002-09 to 2024-12.

# %%
wide = df_portfolio.pivot(index="ds", columns="unique_id", values="y")
spread = (wide["10.0"] - wide["1.0"]).loc["2002-09":"2024-12"]
print(f"Decile 10 minus decile 1: {spread.mean():.2%} a month, {len(spread)} months")

# %% [markdown]
# ## Time Series of Portfolio Returns

# %%
# Pivot for plotting
df_pivot = df_portfolio.pivot(index="ds", columns="unique_id", values="y")
df_pivot = df_pivot[deciles]

fig, ax = plt.subplots(figsize=(12, 6))
for col in df_pivot.columns:
    ax.plot(df_pivot.index, df_pivot[col], label=f"Decile {col}", alpha=0.7)
ax.set_xlabel("Date")
ax.set_ylabel("Monthly Return")
ax.set_title("Corporate Bond Portfolio Returns by Credit Spread Decile")
ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()

# %% [markdown]
# ## Correlation Matrix
#
# Correlation between credit spread deciles shows how returns move together across the credit risk spectrum.

# %%
corr_matrix = df_pivot.corr()

fig, ax = plt.subplots(figsize=(10, 8))
sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="coolwarm", center=0, ax=ax)
ax.set_title("Correlation Matrix of Portfolio Returns by Credit Spread Decile")
plt.tight_layout()
plt.show()

# %% [markdown]
# ## Return Distribution by Decile

# %%
fig, ax = plt.subplots(figsize=(12, 6))
df_pivot.boxplot(ax=ax)
ax.set_xlabel("Credit Spread Decile")
ax.set_ylabel("Monthly Return")
ax.set_title("Distribution of Returns by Credit Spread Decile")
plt.tight_layout()
plt.show()

# %% [markdown]
# ## Credit Spread Decile Definitions
#
# | Decile | Description |
# |--------|-------------|
# | 1 | Lowest credit spread (safest bonds) |
# | 2-9 | Intermediate credit spreads |
# | 10 | Highest credit spread (riskiest bonds) |
#
# Bonds are sorted on their credit spread at the end of the month before the return: the yield minus
# the yield of a Treasury with the same maturity.
# Higher deciles represent bonds with wider credit spreads, typically indicating higher credit risk.

# Proposal: do ETFG's risk and reward scores mean what their names say?

## The question

ETFG publishes a daily Red Diamond risk score and Green Diamond reward score for US-listed ETFs. My submitted paper described their distributions across 2,259 ETFs and recommended screening funds by reward over risk. It never asked whether a high risk score is followed by a volatile month, or a high reward score by a good one. This rebuild asks exactly that.

## Where this starts

The paper, deck and Power BI dashboard (March 2026) used the WRDS etfg.analytics extract: 1,224,378 ETF-days from January 2024 to March 2026. Reading them again: the paper says the panel has 489 trading days, but 1,224,378 / 2,259 = 542; its "mean reward-to-risk ratio of 0.39" is the ratio of the two means, while the dashboard shows 0.45; the pooled correlation treats 542 days of the same fund as independent; and the explanation that the composite risk score "amplifies" its components was never tested. The paper's literature summaries were not checked against the cited papers; nothing here relies on them.

## Plan

1. Load the extract (SHA-256 pinned), reproduce the paper's numbers and check the panel: balance, how often scores change.
2. Measure the risk-reward relationship properly: daily cross-sectional rank correlations and fund-level averages, not one pooled number.
3. Test how the composite risk score relates to its six components.
4. Download daily prices for every ticker (yfinance). At each month end, rank ETFs by score and measure the next month: realized volatility for the risk score, return for the reward score, with Newey-West t-statistics over the months.
5. Test the paper's own recommendation: ETFs with reward-to-risk above 1.0 against the equal-weight universe.
6. Notebook, README, model card, research log and page. The WRDS data, paper, deck and dashboard stay local.

## Limits

26 formation months is a short sample for return tests. yfinance has no prices for funds that closed, so outcome months lose some ETFs. The ETFG scoring method is proprietary.

# Do ETFG's risk and reward scores mean what their names say?

In March 2026 I wrote a paper, a deck and a Power BI dashboard on ETFG's Red Diamond risk and Green Diamond reward scores from WRDS: 1,224,378 ETF-days for 2,259 funds. It described the distributions and recommended screening ETFs by reward over risk, without ever testing the scores against what the funds did next. This rebuild (done after submission) reproduces the paper, checks what the values mean, and tests both scores against the following month.

Full write-up: [`notebooks/ETF_Risk_Reward_Scores.ipynb`](notebooks/ETF_Risk_Reward_Scores.ipynb) (project page: [shubhamozza.github.io/ftec-etf-risk-reward-scores](https://shubhamozza.github.io/ftec-etf-risk-reward-scores/)).

## The story in one minute

1. The paper's numbers reproduce (mean risk 7.17, mean reward 2.79, pooled correlation 0.0082, the same top 10), except the day count (542, not 489), the zero-reward share (41%, not 25%) and the risk tiers.
2. A zero reward is a missing score: the 506,228 zero-reward rows are exactly the rows with no ETFG quant score.
3. 79% of the risk score's variance is the date. Its cross-fund average sits near 9.5 or 5.0 and switched level 38 times; the six components explain 13% of it.
4. Funds that had closed keep getting scores: ADRE has 542 scored days after it closed. yfinance has no prices for 1,173 of the tickers.
5. Against the next month: the risk score ranks volatility (rank correlation 0.68), though trailing volatility ranks it better (0.89). The reward score has no power among scored funds (-0.005, t = -0.20), and the paper's reward-to-risk screen adds +0.12% a month (t = 0.38).

## What I changed from the submitted version

| | Submitted paper | This version | Why |
|---|---|---|---|
| Zero reward | read as no reward | shown to be a missing score | it changes every reward statistic |
| Risk level | "non-linear weighting" of components | variance split by date and fund | the total moves for every fund at once |
| Universe | 2,259 ETFs taken as live | funds without prices checked; two closures confirmed | a balanced panel has no exits |
| Correlation | pooled over 1.2 million rows | daily cross-sections and fund averages | the rows are not independent |
| Validity | none | scores against next-month volatility and return, Newey-West t | the question a screen depends on |
| Screen | recommended | tested | it adds nothing |

## Results

| Number | Paper | This extract |
|---|---|---|
| ETF-days | 1,224,378 | 1,224,378 |
| ETFs | 2,259 | 2,259 |
| Trading days | 489 | 542 |
| Mean risk score | 7.17 | 7.17 |
| Median risk score | 7.63 | 7.63 |
| Mean reward score | 2.79 | 2.79 |
| Median reward score | 3.06 | 3.06 |
| Pooled Pearson correlation | 0.0082 | 0.0082 |
| Mean reward-to-risk, ratio of means | 0.39 | 0.39 |
| Mean reward-to-risk, mean of ratios | 0.45 (dashboard) | 0.45 |
| Low reward / high risk | 55.3% | 55.3% |
| High reward / low risk | 4.3% | 4.3% |
| Mean volatility component | 5.11 | 5.11 |
| Top fund by reward-to-risk | ZJPN 2.160 | ZJPN 2.160 |

![The daily average risk score](figures/fig7_daily_mean_risk.png)

| Test | Mean over months | Newey-West t | Months positive |
|---|---|---|---|
| Risk score vs next-month volatility (rank correlation) | 0.675 | 85.16 | 100% |
| Trailing one-month volatility vs next-month volatility | 0.894 | 124.77 | 100% |
| Risk score, given trailing volatility (Fama-MacBeth slope) | 0.0546 | 2.61 | 88% |
| Reward score vs next-month return (rank correlation) | 0.099 | 2.46 | 69% |
| Quant total score vs next-month return (rank correlation) | -0.004 | -0.17 | 58% |
| Top minus bottom reward quintile, next-month return | 1.00% | 2.84 | 69% |
| Reward score vs next-month return, scored funds only (added) | -0.005 | -0.20 | 46% |
| Top minus bottom reward quintile, scored funds only (added) | 0.16% | 0.70 | 46% |
| Reward-to-risk above 1.0 minus all ETFs, next-month return | 0.12% | 0.38 | 54% |

![Next-month volatility by risk decile](figures/fig3_risk_deciles.png)

![Next-month return by reward quintile](figures/fig4_reward_quintiles.png)

## Claims I registered before downloading prices

| Claim | Statement | Blind | Result |
|---|---|---|---|
| c1 | The extract reproduces the paper's mean risk score 7.17 and mean reward score 2.79 | no | holds |
| c2 | The pooled Pearson correlation of risk and reward rounds to the paper's 0.0082 | no | holds |
| c3 | The panel covers 489 trading days, as the paper states | no | fails |
| c4 | Higher risk scores go with higher next-month volatility (mean monthly rank correlation > 0, t > 2) | yes | holds |
| c5 | The risk score predicts next-month volatility beyond trailing one-month volatility (Fama-MacBeth t > 2) | yes | holds |
| c6 | The top reward quintile beats the bottom quintile in next-month return (t > 2) | yes | holds |
| c7 | ETFs with reward-to-risk above 1.0 beat the equal-weight universe next month (t > 2) | yes | fails |
| c8 | The six risk components explain at least 80% of the composite risk score's variance (linear R-squared) | yes | fails |

5 of 8 hold. c6 holds only because unscored funds (reward recorded as zero) did worse; among scored funds the reward score has no power.

## Changes after pre-registration

No setting or claim was changed. Added after the first run, each labelled in the notebook: the zero-reward check, the reward tests among scored funds, the variance split and daily-level chart, the closed-fund check with two public notices (in `paper/targets.json`), and dropping daily price moves of 100% or more as bad prints. The proposal's remark about the paper's literature summaries was softened to "not checked".

## What is in the repo

| Path | What it is |
|---|---|
| `notebooks/ETF_Risk_Reward_Scores.ipynb` | the write-up: reproduction, what the values mean, the tests against the next month |
| `src/etfscore/` | loading and checks, the price download, the analysis, the full run, figures |
| `config.yaml` | every setting and claim, committed before prices were downloaded |
| `paper/targets.json` | the paper's numbers and two public closure notices |
| `reports/results.json` | everything the run produced |
| `tests/` | unit tests of the quadrant rule, the Newey-West mean and the variance split, and sync tests |
| `HISTORY.md`, `docs/proposal.md`, `MODEL_CARD.md` | research log, plan, and what the scores are fit for |

## How to run it

```bash
pip install -r requirements.txt
# the WRDS etfg.analytics extract is licensed and not included; save it as data/etfg_analytics.csv
# (config.yaml pins its SHA-256)
PYTHONPATH=src python -m etfscore.prices
PYTHONPATH=src python -m etfscore.run_all
python tools/render.py
python tools/make_notebook.py
jupyter nbconvert --to notebook --execute --inplace notebooks/ETF_Risk_Reward_Scores.ipynb
PYTHONPATH=src python -m pytest tests
```

## Limitations

- 26 formation months; a short window for return tests.
- yfinance drops delisted tickers, so the outcome universe is surviving funds.
- ETFG's scoring method is proprietary; the reading of the jumping level is an inference.
- The WRDS data are not redistributed.

## Links

- Portfolio: [shubhamozza.github.io/shubhamoza.github.io](https://shubhamozza.github.io/shubhamoza.github.io/)

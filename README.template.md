# Do ETFG's risk and reward scores mean what their names say?

In March 2026 I wrote a paper, a deck and a Power BI dashboard on ETFG's Red Diamond risk and Green Diamond reward scores from WRDS: {{results.reproduce.n_obs:,}} ETF-days for {{results.reproduce.n_etfs:,}} funds. It described the distributions and recommended screening ETFs by reward over risk, without ever testing the scores against what the funds did next. This rebuild (done after submission) reproduces the paper, checks what the values mean, and tests both scores against the following month.

Full write-up: [`notebooks/ETF_Risk_Reward_Scores.ipynb`](notebooks/ETF_Risk_Reward_Scores.ipynb) (project page: [shubhamozza.github.io/ftec-etf-risk-reward-scores](https://shubhamozza.github.io/ftec-etf-risk-reward-scores/)).

## The story in one minute

1. The paper's numbers reproduce (mean risk {{results.reproduce.risk.mean:.2f}}, mean reward {{results.reproduce.reward.mean:.2f}}, pooled correlation {{results.reproduce.pearson_r:.4f}}, the same top 10), except the day count ({{results.reproduce.n_days}}, not {{targets.submitted.trading_days}}), the zero-reward share ({{results.reproduce.reward_zero_share:.0%}}, not 25%) and the risk tiers.
2. A zero reward is a missing score: the {{results.zero_reward.rows_zero:,}} zero-reward rows are exactly the rows with no ETFG quant score.
3. {{results.variance_shares.risk_total_score.date:.0%}} of the risk score's variance is the date. Its cross-fund average sits near {{results.daily_mean_risk.mean_high_days:.1f}} or {{results.daily_mean_risk.mean_low_days:.1f}} and switched level {{results.daily_mean_risk.n_jumps}} times; the six components explain {{results.composite.r2:.0%}} of it.
4. Funds that had closed keep getting scores: ADRE has {{results.closed.known.ADRE.rows_after}} scored days after it closed. yfinance has no prices for {{results.closed.n_unpriced:,}} of the tickers.
5. Against the next month: the risk score ranks volatility (rank correlation {{results.risk_validity.ic.mean:.2f}}), though trailing volatility ranks it better ({{results.risk_validity.ic_trailing_vol.mean:.2f}}). The reward score has no power among scored funds ({{results.reward_scored.ic.mean:+.3f}}, t = {{results.reward_scored.ic.t:.2f}}), and the paper's reward-to-risk screen adds {{results.screen.excess.mean:+.2%}} a month (t = {{results.screen.excess.t:.2f}}).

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

{{table:reproduce}}

![The daily average risk score](figures/fig7_daily_mean_risk.png)

{{table:validity}}

![Next-month volatility by risk decile](figures/fig3_risk_deciles.png)

![Next-month return by reward quintile](figures/fig4_reward_quintiles.png)

## Claims I registered before downloading prices

{{table:claims}}

{{results.prose.n_hold}} of {{results.prose.n_claims}} hold. c6 holds only because unscored funds (reward recorded as zero) did worse; among scored funds the reward score has no power.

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

- {{results.monthly.n_months}} formation months; a short window for return tests.
- yfinance drops delisted tickers, so the outcome universe is surviving funds.
- ETFG's scoring method is proprietary; the reading of the jumping level is an inference.
- The WRDS data are not redistributed.

## Links

- Portfolio: [shubhamozza.github.io/shubhamoza.github.io](https://shubhamozza.github.io/shubhamoza.github.io/)

"""Write notebooks/ETF_Risk_Reward_Scores.ipynb (executed afterwards with nbconvert).

The notebook reloads the ETFG extract and the monthly panel, recomputes the main numbers and checks each against
reports/results.json. Prose numbers are {{tokens}} rendered by tools/render.py.

    python tools/make_notebook.py           write the notebook
    python tools/make_notebook.py --check   exit 1 if the notebook's text is out of date (used by the tests)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from render import load_context, render_text  # noqa: E402

OUT = ROOT / "notebooks" / "ETF_Risk_Reward_Scores.ipynb"

CELLS = [
("md", """# Do ETFG's risk and reward scores mean what their names say?

ETFG publishes a daily Red Diamond risk score and Green Diamond reward score for US-listed ETFs, and WRDS carries them.
In March 2026 I wrote a paper, a deck and a Power BI dashboard on {{results.reproduce.n_obs:,}} ETF-days of these scores
for {{results.reproduce.n_etfs:,}} funds. It found a mean risk score of {{targets.submitted.risk_mean}} against a mean reward of {{targets.submitted.reward_mean}}, almost no
correlation between them, and a top-10 list by reward over risk, and it recommended screening ETFs on that ratio. It
never asked whether a high risk score is followed by a volatile month, or a high reward score by a good one. This
notebook rebuilds it after submission and asks that question.

Short version. Every number in the paper reproduces, apart from three it got wrong: the panel has
{{results.reproduce.n_days}} trading days, not {{targets.submitted.trading_days}}; {{results.reproduce.reward_zero_share:.0%}}
of ETF-days have a zero reward, not 25%; and the risk tiers are off. Looking closer, the scores are not what the paper took
them for. A zero reward means ETFG has not scored the fund. The risk score is mostly a common level that jumps between
about 5 and about 9.5 for every fund at once. Funds that had closed keep receiving scores. Against the next month, the
risk score ranks volatility well (rank correlation {{results.risk_validity.ic.mean:.2f}}) but trailing volatility ranks it
better ({{results.risk_validity.ic_trailing_vol.mean:.2f}}). The reward score has no power among the funds it actually
scores, and the paper's screen does not beat the universe.

Main results.

* Next-month volatility by risk decile rises {{results.prose.decile_ratio:.1f}} times from the lowest to the highest decile.
* Reward among scored funds: rank correlation with next-month return {{results.reward_scored.ic.mean:+.3f}} (t =
  {{results.reward_scored.ic.t:.2f}}).
* Reward-to-risk above 1.0 minus all ETFs: {{results.screen.excess.mean:+.2%}} a month (t = {{results.screen.excess.t:.2f}}).
* {{results.prose.n_hold}} of the {{results.prose.n_claims}} claims I registered before downloading prices hold."""),

("md", """## 0. Setup

The code is in `src/etfscore/`. `data.py` loads the extract (refusing any file whose SHA-256 differs from the registered
one) and the prices, `prices.py` downloads daily closes from yfinance, `analysis.py` has the checks and tests, and
`python -m etfscore.run_all` writes `reports/results.json` and the figures. This cell loads both, plus the monthly panel the
run saved, and defines the usual helpers."""),

("code", """import json, sys
from pathlib import Path

import numpy as np
import pandas as pd
from IPython.display import Image, display

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
from etfscore import analysis as A, data as D
from etfscore.config import load_config

cfg = load_config()
res = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
df = D.load_scores(cfg)
m = pd.read_parquet(ROOT / "data" / "monthly_panel.parquet")
pd.set_option("display.width", 170)
pd.set_option("display.max_colwidth", None)

def tab(name):
    t = res["tables"][name]
    return pd.DataFrame(t["rows"], columns=t["columns"])

def fig(key):
    display(Image(str(ROOT / res["figures"][key])))

def same(a, b, tol=1e-9):
    assert np.isclose(a, b, rtol=tol, atol=tol), (a, b)

print(df.shape, df.ticker.nunique(), "ETFs,", df.date.nunique(), "days")"""),

("md", """## 1. The paper, and where I left off

The paper asked four questions: is risk related to reward, which risk components drive the total, how do ETFs split into
risk-reward quadrants, and which ETFs have the best reward-to-risk ratio. It answered each with descriptive statistics
and a Power BI dashboard. Reading it again:

| | Submitted paper | This version | Why |
|---|---|---|---|
| Panel length | {{targets.submitted.trading_days}} trading days | {{results.reproduce.n_days}}, counted | {{results.reproduce.n_obs:,}} rows / {{results.reproduce.n_etfs:,}} ETFs = {{results.prose.obs_over_etfs:.0f}} |
| Zero reward | "25% of ETFs score exactly zero" (from a 25th percentile of 0) | the share counted, and what a zero means | a percentile gives only a lower bound |
| Mean reward-to-risk | {{targets.submitted.rr_mean_paper}} in the paper, {{targets.submitted.rr_mean_dashboard}} on the dashboard | both computed and named | one is a ratio of means, the other a mean of ratios |
| Correlation | one pooled number over 1.2 million rows | daily cross-sections and fund averages | 542 days of the same fund are not independent |
| Composite risk | above the component average, "non-linear weighting" | regression on the components and a variance split | the explanation was never tested |
| Validity | not tested | scores against next-month volatility and returns | the question a screen depends on |

The paper's literature summaries were not checked against the cited papers, and nothing here relies on them."""),

("md", """## 2. The data

The extract is the one the paper used, pulled from WRDS (`etfg.analytics`). It is licensed and is not in this repository;
`config.yaml` pins its SHA-256. Each row is one ETF on one day with the total risk score, its six components, the reward
score and ETFG's separate quant score. First, the shape of the panel."""),

("code", """p = res["panel"]
same(df.groupby("ticker").size().min(), p["rows_per_etf_min"])
print({k: p[k] for k in ["rows_per_etf_min", "rows_per_etf_max", "balanced", "n_reward_always_zero"]})
print("share of days a score changes:", {k: round(v, 3) for k, v in p["daily_change_share"].items()})"""),

("md", """Every one of the {{results.reproduce.n_etfs:,}} ETFs has exactly {{results.panel.rows_per_etf_min}} rows, one for
each day from {{results.reproduce.first}} to {{results.reproduce.last}}. A real ETF universe gains and loses funds every
month, so a perfectly balanced panel is the first sign that some rows describe funds that were not trading. The risk score
changes on {{results.panel.daily_change_share.risk_total_score:.0%}} of days; {{results.panel.n_reward_always_zero}}
funds have a reward of zero on every day."""),

("md", """## 3. Reproducing the paper

Before testing anything new, I recompute the paper's numbers from the same extract, using its own definitions (the
quadrants at 5.0, risk tiers at 3, 5 and 7)."""),

("code", """same(df.risk_total_score.mean(), res["reproduce"]["risk"]["mean"])
same(df.risk_total_score.corr(df.reward_score), res["reproduce"]["pearson_r"])
display(tab("reproduce"))
tab("tiers")"""),

("md", """The means, medians, pooled correlation ({{results.reproduce.pearson_r:.4f}}), quadrant shares, component means and all
{{results.prose.n_top_rr_match}} of the top-10 funds by reward-to-risk match the paper exactly. Three things do not. The
panel has {{results.reproduce.n_days}} trading days, not {{targets.submitted.trading_days}}. The risk tiers the paper gave
as approximate are off by several points (Medium {{results.reproduce.tiers.Medium:.1%}}, not about {{targets.submitted.tier_shares_approx.Medium:.0%}}). And the two
"mean reward-to-risk" numbers are different statistics: {{results.reproduce.rr_ratio_of_means:.2f}} is the mean reward over
the mean risk, {{results.reproduce.rr_mean_of_ratios:.2f}} the mean of each row's ratio. Both are fine; the paper should
have said which."""),

("code", """fig("dist")"""),

("md", """## 4. What a zero reward means

The paper read the pile of zeros in the reward distribution as funds with no measurable reward. A zero could also mean
ETFG did not score the fund. ETFG's quant score is a separate field that is blank when there is no score, so I compare the
two row by row."""),

("code", """z = res["zero_reward"]
same(((df.reward_score == 0) & df.quant_total_score.isna()).sum(), z["rows_both"])
z"""),

("md", """The zeros and the blanks are the same rows: {{results.zero_reward.rows_zero:,}} ETF-days have a zero reward,
{{results.zero_reward.rows_quant_missing:,}} have no quant score, and they overlap completely
({{results.zero_reward.zero_without_missing}} exceptions either way). A zero reward is a missing value stored as 0. That
changes the paper's headline: the mean reward of {{results.reproduce.reward.mean:.2f}}, the "{{results.reproduce.reward_zero_share:.0%}}
score zero" and most of the "low reward" quadrants are partly a count of unscored funds."""),

("md", """## 5. The risk score moves for every fund at once

The paper noticed that the total risk score (mean {{results.reproduce.risk.mean:.2f}}) sits far above the average of its six
components ({{results.reproduce.mean_of_components:.2f}}) and guessed at non-linear weighting. Two checks: how much of each
score's variance comes from the date alone and how much from the fund alone, and how well the components explain the
total."""),

("code", """same(A.variance_shares(df, ["risk_total_score"])["risk_total_score"]["date"], res["variance_shares"]["risk_total_score"]["date"])
fig("daily_mean")
display(tab("variance"))
print("R-squared of total on the six components:", round(res["composite"]["r2"], 3))"""),

("md", """{{results.variance_shares.risk_total_score.date:.0%}} of the total risk score's variance is the date: on a given day
every fund moves together. The average across funds sits near {{results.daily_mean_risk.mean_high_days:.1f}} on
{{results.daily_mean_risk.n_high}} days and near {{results.daily_mean_risk.mean_low_days:.1f}} on
{{results.daily_mean_risk.n_low}} others, and it switches level {{results.daily_mean_risk.n_jumps}} times, sometimes for a
single day. The components hardly move with the date at all (the volatility component's date share is
{{results.variance_shares.risk_volatility.date:.2%}}), and together they explain only {{results.composite.r2:.0%}} of the
total. The likeliest reading is that ETFG rescales the total from time to time; the extract does not say why. The paper's
mean of {{targets.submitted.risk_mean}} is an average of two scales, and its very high risk tier depends on which days were on the high
scale. Within a day, the scores still rank funds (average within-day sd {{results.daily_mean_risk.within_day_sd:.2f}}),
so the tests below use ranks within each date."""),

("md", """## 6. Funds that had closed are still scored

The balanced panel raised a question that the price download answers: yfinance returns no prices in 2024-2026 for
{{results.closed.n_unpriced:,}} of the {{results.reproduce.n_etfs:,}} tickers ({{results.closed.unpriced_obs_share:.0%}} of
the rows). yfinance drops delisted tickers, so a missing price does not by itself prove a fund closed, but two that I could
check in public notices did: ADRE closed after {{targets.outside.closed.ADRE.last_trade}} and AMJ last traded on
{{targets.outside.closed.AMJ.last_trade}}."""),

("code", """res["closed"]["known"]"""),

("md", """The extract gives ADRE {{results.closed.known.ADRE.rows_after}} rows after it closed, with
{{results.closed.known.ADRE.risk_values_after}} different risk scores and {{results.closed.known.ADRE.reward_values_after}}
different reward scores. AMJ gets {{results.closed.known.AMJ.rows_after}} rows after its last trade. So some of the
"2,259 ETFs" are funds that no longer exist, still being scored. The tests below use only funds with prices in the
outcome month, so they are not affected; the paper's universe counts are."""),

("md", """## 7. Risk and reward, measured properly

The paper's correlation pools 1.2 million rows as if each were independent, and its p-value below 0.001 comes from that
row count. Two better measures: the rank correlation across funds on each day, and the correlation of each fund's
average scores."""),

("code", """c = res["correlations"]
print({k: round(v, 3) for k, v in c.items() if k != "daily"})
fig("daily")"""),

("md", """Across funds on a given day, risk and reward have a rank correlation of {{results.correlations.daily_spearman_mean:.2f}}
on average (between {{results.correlations.daily_spearman_min:.2f}} and {{results.correlations.daily_spearman_max:.2f}}),
and fund averages correlate at {{results.correlations.fund_mean_spearman:.2f}}. The pooled figure is near zero partly
because the common level of the risk score swings while reward does not. The paper's conclusion, that the scores are only
weakly related, survives; its statistic did not measure it."""),

("md", """## 8. From scores to outcomes

A risk score should rank funds by how volatile they will be; a reward score should rank them by how well they will do.
I test both against the following month.

| Choice | Setting | Why |
|---|---|---|
| Formation | the last ETFG date of each month, January 2024 to February 2026 | one cross-section per month; {{results.monthly.n_months}} months |
| Outcomes | next calendar month's return and annualized volatility of daily returns | what each score claims to describe |
| Universe | funds with at least {{config.analysis.min_days}} days of prices in the outcome month (about {{results.monthly.etfs_per_month_ret:,.0f}} a month) | unpriced and closed funds drop out |
| Measure | Spearman rank correlation each month, then its mean | ranks within a date ignore the score's jumping level |
| Inference | Newey-West t-statistic over months, 3 lags | months overlap in their information |
| Baseline | trailing one-month volatility for the risk score | the cheapest volatility forecast there is |

No model is fitted, so there is no training set to leak: each score is taken as ETFG published it at month end and
compared with a month it had not seen. One data-cleaning step was added before the tests were run: daily moves of 100% or
more are dropped as bad prints."""),

("md", """## 9. The risk score against next-month volatility"""),

("code", """same(A.ic(m, "risk_total_score", "vol_next").mean(), res["risk_validity"]["ic"]["mean"])
fig("deciles")
tab("validity").iloc[:3]"""),

("md", """The risk score works as a volatility ranking. Its rank correlation with next-month volatility averages
{{results.risk_validity.ic.mean:.2f}}, positive in every month, and the median volatility rises from
{{results.risk_validity.decile_vol.1:.0%}} a year in the lowest decile to {{results.risk_validity.decile_vol.10:.0%}} in the
highest. But last month's own volatility does better ({{results.risk_validity.ic_trailing_vol.mean:.2f}}). Given trailing
volatility, the risk score still adds a little (Fama-MacBeth t = {{results.risk_validity.fama_macbeth.t:.2f}}), so it
carries some information about funds beyond their recent moves. It says nothing about returns: its rank correlation with
next-month return is {{results.risk_validity.ic_risk_return.mean:+.3f}} (t = {{results.risk_validity.ic_risk_return.t:.2f}})."""),

("md", """## 10. The reward score against next-month return"""),

("code", """same(A.ic(m, "reward_score", "ret_next").mean(), res["reward_validity"]["ic"]["mean"])
fig("quintiles")
tab("validity").iloc[3:8]"""),

("md", """At first the reward score seems to work: the top quintile beat the bottom by {{results.reward_validity.spread.mean:.2%}}
a month (t = {{results.reward_validity.spread.t:.2f}}), which is what I registered as c6. But section 4 showed the bottom of
the reward ranking is the unscored funds. Among funds ETFG actually scores, the rank correlation is
{{results.reward_scored.ic.mean:+.3f}} (t = {{results.reward_scored.ic.t:.2f}}) and the quintile spread
{{results.reward_scored.spread.mean:+.2%}} (t = {{results.reward_scored.spread.t:.2f}}). The whole effect is scored against
unscored funds ({{results.reward_scored.scored_minus_unscored.mean:+.2%}} a month, t =
{{results.reward_scored.scored_minus_unscored.t:.2f}}): whether ETFG covers a fund told you something in this period, and the
score itself did not. ETFG's separate quant score has no power either
({{results.reward_validity.ic_quant.mean:+.3f}}, t = {{results.reward_validity.ic_quant.t:.2f}})."""),

("code", """fig("ic")"""),

("md", """## 11. The paper's screen

The paper's first recommendation was to keep ETFs with reward-to-risk above 1.0. Each month that left about
{{results.screen.n_screen_mean:.0f}} priced funds; I compare their equal-weight next-month return with all priced funds."""),

("code", """fig("screen")
tab("validity").iloc[[8]]"""),

("md", """The screen returned {{results.screen.screen_mean:.2%}} a month against {{results.screen.universe_mean:.2%}} for the
universe, a difference of {{results.screen.excess.mean:+.2%}} with t = {{results.screen.excess.t:.2f}}. Over the
{{results.monthly.n_months}} months it compounded to {{results.screen.screen_cum:.0%}} against {{results.screen.universe_cum:.0%}}.
It did no harm and no good."""),

("md", """## 12. The claims I registered before downloading prices

I wrote these in `config.yaml` and committed them before any price was downloaded. c1 to c3 are not blind because the
paper gave those numbers and I had counted the rows."""),

("code", """tab("claims")"""),

("md", """{{results.prose.n_hold}} of {{results.prose.n_claims}} hold. c3 fails (the paper's day count is wrong), c7 fails (the
screen adds nothing) and c8 fails (the components explain {{results.composite.r2:.0%}} of the total). c6 holds as
registered, but section 10 shows it holds for the wrong reason, so I do not count it as support for the reward score."""),

("md", """## 13. Re-evaluation

What holds up. The paper's arithmetic: every descriptive number it computed from the extract reproduces, including the
top-10 list. Its broad conclusion that ETFG risk and reward are weakly related survives a better measure.

What does not. The paper's reading of the scores. Zero reward is missing data, not zero reward. The {{targets.submitted.risk_mean}} mean risk is an
average of two scales. Part of the universe is closed funds. And the recommendation to screen on reward over risk has no
support in the following month's returns.

Why, in order. First, I described the data without checking what its values meant: a blank field coded as zero, a level
that jumps for every fund on the same day, and a panel with no entries or exits should each have been questioned. Second,
I treated a score as a measurement of what its name says without testing it against outcomes. Third, the pooled
correlation and its p-value hid the panel structure.

What I got wrong in the plan. I expected the RR screen to beat the universe (c7) and the components to explain the total
(c8). Against my proposal: everything planned was done. Added after the first run, each labelled where it appears: the
zero-reward check, the reward tests among scored funds, the variance split and daily-level chart, the closed-fund check
with two public notices, and the cleaning of 100% daily moves.

Limits. {{results.monthly.n_months}} months is a short sample for return tests, and 2024-2026 was a strong market. yfinance has
no prices for delisted funds, so the outcome universe is today's surviving ETFs. ETFG's method is proprietary, so the
explanation of the jumping level is an inference from the data."""),

("md", """## 14. Wrap up

Partly. The Red Diamond risk score means roughly what it says within a day: higher-scored funds were more volatile the
next month, though trailing volatility ranks them better. The Green Diamond reward score does not: once the unscored funds
it records as zero are set aside, it has no link to next month's return. My paper's numbers were right, and my reading of
them was not."""),
]


def build(ctx: dict) -> nbf.NotebookNode:
    cells = []
    for kind, text in CELLS:
        if kind == "md":
            cells.append(nbf.v4.new_markdown_cell(render_text(text, ctx)))
        else:
            cells.append(nbf.v4.new_code_cell(text))
    nb = nbf.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    return nb


def markdown_of(nb) -> list[str]:
    return [c["source"] for c in nb["cells"] if c["cell_type"] == "markdown"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    nb = build(load_context(ROOT))
    if args.check:
        current = nbf.read(OUT, as_version=4) if OUT.exists() else None
        if current is None or markdown_of(current) != markdown_of(nb):
            print("out of date:", OUT.relative_to(ROOT))
            sys.exit(1)
        print("up to date")
    else:
        OUT.parent.mkdir(exist_ok=True)
        nbf.write(nb, OUT)
        print(OUT.relative_to(ROOT))

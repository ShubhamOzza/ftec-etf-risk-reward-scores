# Research log

Each entry matches one commit.

## 1. Starting point and pre-registration

In March 2026 I wrote a paper, a 17-slide deck with a speaker script, and a four-page Power BI dashboard on ETFG risk and reward scores from WRDS (1,224,378 ETF-days, 2,259 funds, January 2024 to March 2026). The paper names no course; the timing and the Power BI work match the case presentations in FTEC 6V99 that spring. It described the distributions, a pooled correlation, quadrants at 5.0 and a top-10 list by reward-to-risk, and recommended screening on that ratio. It never tested the scores against outcomes. The paper, deck, dashboard, pull scripts and the WRDS extract stay local.

Reading it again: the stated 489 trading days cannot be right (1,224,378 / 2,259 = 542); the "mean RR ratio 0.39" is a ratio of means while the dashboard shows 0.45; the pooled correlation ignores the panel; and the "non-linear weighting" explanation was untested. Before downloading any price I committed `config.yaml`: the extract's SHA-256, the reproduction checks, monthly formation, next-month volatility and return outcomes, Newey-West inference, the RR screen and eight claims (c1 to c3 not blind).

## 2. Prices, reproduction, what the values mean, the tests and the write-up

yfinance returned prices for 1,086 of 2,259 tickers. Two of the missing ones I could check publicly had closed (ADRE in March 2023, AMJ in May 2024), yet the extract scores them through March 2026. Every descriptive number in the paper reproduces except the day count (542), the zero-reward share (41%, not 25%) and the tier shares.

After the first run I added checks, each labelled in the notebook: zero reward is exactly where the quant score is missing (506,228 rows); 79% of the total risk score's variance is the date, with the cross-fund mean switching between about 9.5 and 5.0 38 times; the components explain 13% of the total. I also dropped daily price moves of 100% or more as bad prints, fixed a crash on the last formation month (no outcome month), and softened the proposal's remark about the literature to "not checked".

Results: the risk score's monthly rank correlation with next-month volatility is 0.68 (trailing volatility 0.89; Fama-MacBeth t 2.61). The top reward quintile beats the bottom (t 2.84), but among scored funds the reward score has no power (t -0.20, spread t 0.70). The RR screen adds 0.12% a month (t 0.38). Five of eight claims hold.

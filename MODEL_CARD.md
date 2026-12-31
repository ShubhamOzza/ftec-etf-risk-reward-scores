# Model card: ETFG risk and reward scores, as tested here

No model is trained in this repository. This card describes the two third-party scores that were tested, what they were tested on, and what the tests support. The numbers are in `README.md` and the notebook.

## What they are

ETFG's Red Diamond total risk score (0 to 10, with six components) and Green Diamond reward score (0 to 10), published daily for US-listed ETFs and carried by WRDS in `etfg.analytics`. The method is proprietary.

## What the tests support

- The risk score ranks funds by next-month volatility within a date, and adds a little to trailing volatility. Its level is not comparable across dates: it jumps between two scales for every fund at once.
- The reward score has no measurable link to next-month return among the funds it scores. A reward of zero means the fund is not scored.

## Out of scope

- Comparing risk scores across dates, or reading the level as absolute risk.
- Selecting ETFs on reward or on reward over risk.

## Data

The WRDS extract used by the submitted paper (January 2024 to March 2026, checked against a registered SHA-256), and yfinance daily prices for the tickers that still have them.

## Evaluation

Monthly Spearman rank correlations with next-month volatility and return, Fama-MacBeth regressions, quintile and screen portfolios, all with Newey-West t-statistics over 26 months. Eight claims were committed before prices were downloaded.

## Limitations

- Short window; surviving funds only in the outcomes.
- Some tickers in the extract are funds that had closed.

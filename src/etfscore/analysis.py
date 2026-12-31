"""Reproduction of the paper's numbers, panel checks, and the tests of what the scores predict."""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats


def nw_mean(x, lags: int) -> dict:
    """Mean of a monthly series with a Newey-West t-statistic."""
    x = pd.Series(x).dropna()
    m = sm.OLS(x.to_numpy(), np.ones(len(x))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return {"mean": float(m.params[0]), "t": float(m.tvalues[0]), "p": float(m.pvalues[0]), "n": int(len(x)),
            "share_positive": float((x > 0).mean())}


def quadrant(risk, reward, cut):
    """The paper's quadrant rule, as in its own code."""
    return np.select([(risk <= cut) & (reward >= cut), (risk > cut) & (reward >= cut), risk <= cut],
                     ["High Reward / Low Risk", "High Reward / High Risk", "Low Reward / Low Risk"], "Low Reward / High Risk")


def reproduce(df: pd.DataFrame, cfg: dict) -> dict:
    cut = cfg["data"]["quadrant_cut"]
    r, w = df.risk_total_score, df.reward_score
    desc = lambda s: {"mean": float(s.mean()), "sd": float(s.std()), "min": float(s.min()), "p25": float(s.quantile(.25)),
                      "median": float(s.median()), "p75": float(s.quantile(.75)), "max": float(s.max())}
    pr = stats.pearsonr(r, w)
    q = pd.Series(quadrant(r, w, cut)).value_counts(normalize=True)
    rr = w / r
    tiers = pd.cut(r, [0, 3, 5, 7, 10], include_lowest=True, labels=["Low", "Medium", "High", "Very High"]).value_counts(normalize=True)
    fund_rr = rr.groupby(df.ticker).mean().sort_values(ascending=False)
    return {"n_obs": len(df), "n_etfs": int(df.ticker.nunique()), "n_days": int(df.date.nunique()),
            "first": str(df.date.min().date()), "last": str(df.date.max().date()),
            "risk": desc(r), "reward": desc(w), "pearson_r": float(pr.statistic), "pearson_p": float(pr.pvalue),
            "rr_ratio_of_means": float(w.mean() / r.mean()), "rr_mean_of_ratios": float(rr.mean()),
            "rr_mean_of_fund_means": float(fund_rr.mean()),
            "quadrants": {k: float(v) for k, v in q.items()}, "tiers": {str(k): float(v) for k, v in tiers.items()},
            "component_means": {c: float(df[c].mean()) for c in cfg["data"]["components"]},
            "mean_of_components": float(df[cfg["data"]["components"]].mean(axis=1).mean()),
            "reward_zero_share": float((w == 0).mean()),
            "top_rr": {k: float(v) for k, v in fund_rr.head(10).items()},
            "n_rr_above_screen_funds": int((fund_rr > cfg["data"]["rr_screen"]).sum())}


def panel(df: pd.DataFrame) -> dict:
    per = df.groupby("ticker").size()
    g = df.groupby("ticker")
    ch = {c: float((g[c].diff().fillna(0) != 0).mean()) for c in ["risk_total_score", "reward_score"]}
    const = {c: int((g[c].nunique() == 1).sum()) for c in ["risk_total_score", "reward_score"]}
    always_zero = int((g.reward_score.max() == 0).sum())
    return {"rows_per_etf_min": int(per.min()), "rows_per_etf_max": int(per.max()), "balanced": bool(per.nunique() == 1),
            "daily_change_share": ch, "n_constant": const, "n_reward_always_zero": always_zero,
            "quant_missing_share": float(df.quant_total_score.isna().mean())}


def correlations(df: pd.DataFrame) -> dict:
    daily = df.groupby("date").apply(lambda x: stats.spearmanr(x.risk_total_score, x.reward_score).statistic, include_groups=False)
    fm = df.groupby("ticker")[["risk_total_score", "reward_score"]].mean()
    within = df.groupby("ticker").apply(lambda x: x.risk_total_score.corr(x.reward_score), include_groups=False).dropna()
    return {"daily_spearman_mean": float(daily.mean()), "daily_spearman_min": float(daily.min()), "daily_spearman_max": float(daily.max()),
            "fund_mean_pearson": float(fm.risk_total_score.corr(fm.reward_score)),
            "fund_mean_spearman": float(stats.spearmanr(fm.risk_total_score, fm.reward_score).statistic),
            "within_fund_median": float(within.median()), "n_within": int(len(within)),
            "daily": {str(k.date()): float(v) for k, v in daily.items()}}


def composite(df: pd.DataFrame, comps: list[str]) -> dict:
    X = sm.add_constant(df[comps])
    m = sm.OLS(df.risk_total_score, X).fit()
    avg = df[comps].mean(axis=1)
    return {"r2": float(m.rsquared), "coef": {c: float(m.params[c]) for c in comps},
            "spearman_with_mean": float(stats.spearmanr(df.risk_total_score, avg).statistic),
            "pearson_with_mean": float(df.risk_total_score.corr(avg))}


def monthly_panel(df: pd.DataFrame, px: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """One row per formation month and ETF: scores at the month's last ETFG date, trailing and next-month outcomes."""
    a = cfg["analysis"]
    ret = px.pct_change(fill_method=None)
    ret = ret.where(ret.abs() < 1)                               # drop impossible daily moves (bad prints of +-100%)
    month = ret.index.to_period("M")
    mret = (1 + ret).groupby(month).prod(min_count=1) - 1
    nobs = ret.notna().groupby(month).sum()
    mvol = ret.groupby(month).std() * np.sqrt(252)
    mret = mret.where(nobs >= a["min_days"])
    mvol = mvol.where(nobs >= a["min_days"])
    last = df.groupby(df.date.dt.to_period("M")).date.max()
    rows = []
    for per, d in last.items():
        nxt = per + 1
        if nxt not in mret.index:
            continue
        if mret.loc[nxt].notna().sum() == 0:
            continue
        s = df[df.date == d].set_index("ticker")
        out = s[cfg["data"]["score_cols"]].copy()
        out["rr"] = s.reward_score / s.risk_total_score
        out["month"] = str(per)
        out["ret_next"] = mret.loc[nxt].reindex(out.index)
        out["vol_next"] = mvol.loc[nxt].reindex(out.index)
        out["vol_trail"] = mvol.loc[per].reindex(out.index) if per in mvol.index else np.nan
        rows.append(out.reset_index())
    return pd.concat(rows, ignore_index=True)


def ic(m: pd.DataFrame, score: str, outcome: str) -> pd.Series:
    def f(x):
        x = x[[score, outcome]].dropna()
        return stats.spearmanr(x[score], x[outcome]).statistic if len(x) > 30 else np.nan
    return m.groupby("month").apply(f, include_groups=False)


def fama_macbeth(m: pd.DataFrame) -> pd.Series:
    def f(x):
        x = x[["vol_next", "vol_trail", "risk_total_score"]].dropna()
        if len(x) < 30:
            return np.nan
        return sm.OLS(x.vol_next, sm.add_constant(x[["vol_trail", "risk_total_score"]])).fit().params["risk_total_score"]
    return m.groupby("month").apply(f, include_groups=False)


def quintiles(m: pd.DataFrame, score: str, outcome: str) -> pd.DataFrame:
    def f(x):
        x = x[[score, outcome]].dropna()
        q = pd.qcut(x[score].rank(method="first"), 5, labels=[1, 2, 3, 4, 5])
        return x.groupby(q, observed=True)[outcome].mean()
    return m.groupby("month").apply(f, include_groups=False)


def screen(m: pd.DataFrame, cut: float) -> pd.DataFrame:
    def f(x):
        x = x.dropna(subset=["ret_next"])
        sel = x[x.rr > cut]
        return pd.Series({"screen": sel.ret_next.mean(), "universe": x.ret_next.mean(), "n_screen": len(sel), "n": len(x)})
    return m.groupby("month").apply(f, include_groups=False)


def deciles_vol(m: pd.DataFrame) -> pd.Series:
    x = m.dropna(subset=["vol_next"])
    d = x.groupby("month", group_keys=False).apply(lambda g: pd.qcut(g.risk_total_score.rank(method="first"), 10, labels=range(1, 11)), include_groups=False)
    return x.groupby(d.astype(int)).vol_next.median()


def variance_shares(df: pd.DataFrame, cols: list[str]) -> dict:
    """Share of each score's variance explained by the date alone and by the fund alone (one-way group means).
    Added after the first run."""
    out = {}
    for c in cols:
        v = df[c].var()
        out[c] = {"date": float(df.groupby("date")[c].transform("mean").var() / v),
                  "fund": float(df.groupby("ticker")[c].transform("mean").var() / v)}
    return out


def daily_mean(df: pd.DataFrame) -> dict:
    s = df.groupby("date").risk_total_score.mean()
    jumps = s.diff().abs() > 2
    return {"n_high": int((s > 8).sum()), "n_low": int((s < 6).sum()), "n_mid": int(((s >= 6) & (s <= 8)).sum()), "n_jumps": int(jumps.sum()),
            "mean_high_days": float(df[df.date.isin(s[s > 8].index)].risk_total_score.mean()),
            "mean_low_days": float(df[df.date.isin(s[s < 6].index)].risk_total_score.mean()),
            "within_day_sd": float(df.groupby("date").risk_total_score.std().mean()),
            "min": float(s.min()), "max": float(s.max()), "min_date": str(s.idxmin().date()), "max_date": str(s.idxmax().date()),
            "series": {str(k.date()): float(v) for k, v in s.items()}}


def closed_funds(df: pd.DataFrame, px: pd.DataFrame, known: dict) -> dict:
    """Tickers with no yfinance prices in the sample, and the scores of funds known to have stopped trading.
    Added after the first run."""
    alive = {c for c in px.columns if px[c].notna().any()}
    df = df.assign(priced=df.ticker.isin(alive))
    out = {"n_unpriced": int((~df.groupby("ticker").priced.first()).sum()),
           "unpriced_obs_share": float((~df.priced).mean()),
           "mean_risk_priced": float(df[df.priced].risk_total_score.mean()), "mean_risk_unpriced": float(df[~df.priced].risk_total_score.mean()),
           "mean_reward_priced": float(df[df.priced].reward_score.mean()), "mean_reward_unpriced": float(df[~df.priced].reward_score.mean()),
           "zero_reward_priced": float((df[df.priced].reward_score == 0).mean()), "zero_reward_unpriced": float((df[~df.priced].reward_score == 0).mean()),
           "known": {}}
    for t, k in known.items():
        x = df[(df.ticker == t) & (df.date > pd.Timestamp(k["last_trade"]))]
        out["known"][t] = {"rows_after": int(len(x)), "risk_values_after": int(x.risk_total_score.nunique()),
                           "reward_values_after": int(x.reward_score.nunique()), "last_trade": k["last_trade"]}
    return out

"""Reproduce the paper, check the panel, and test the scores against the next month; writes reports/results.json and
the figures.

    PYTHONPATH=src python -m etfscore.run_all          (prices must be cached: python -m etfscore.prices)
"""
from __future__ import annotations

import json

import pandas as pd

from . import analysis as A, data as D, figures as G
from .config import ROOT, load_config, load_targets


def main() -> None:
    cfg, tg = load_config(), load_targets()
    sub, lags = tg["submitted"], cfg["analysis"]["newey_west_lags"]
    df = D.load_scores(cfg)
    px = D.load_prices()
    res = {"reproduce": A.reproduce(df, cfg), "panel": A.panel(df), "correlations": A.correlations(df),
           "composite": A.composite(df, cfg["data"]["components"])}
    res["variance_shares"] = A.variance_shares(df, ["risk_total_score", "reward_score"] + cfg["data"]["components"])
    res["daily_mean_risk"] = A.daily_mean(df)
    res["closed"] = A.closed_funds(df, px, tg["outside"]["closed"])
    tick = df.ticker.unique()
    res["prices"] = {"n_with_prices": int(px.reindex(columns=tick).notna().any().sum()), "n_tickers": len(tick)}

    m = A.monthly_panel(df, px, cfg)
    m.to_parquet(ROOT / "data" / "monthly_panel.parquet", index=False)
    ic_risk, ic_rew, ic_quant = A.ic(m, "risk_total_score", "vol_next"), A.ic(m, "reward_score", "ret_next"), A.ic(m, "quant_total_score", "ret_next")
    ic_trail = A.ic(m, "vol_trail", "vol_next")
    ic_risk_ret = A.ic(m, "risk_total_score", "ret_next")
    fm = A.fama_macbeth(m)
    q = A.quintiles(m, "reward_score", "ret_next")
    sc = A.screen(m, cfg["data"]["rr_screen"])
    dec = A.deciles_vol(m)
    res["monthly"] = {"n_months": int(m.month.nunique()), "first": m.month.min(), "last": m.month.max(),
                      "etfs_per_month_ret": float(m.dropna(subset=["ret_next"]).groupby("month").size().mean()),
                      "etfs_per_month_vol": float(m.dropna(subset=["vol_next"]).groupby("month").size().mean())}
    res["risk_validity"] = {"ic": A.nw_mean(ic_risk, lags), "ic_trailing_vol": A.nw_mean(ic_trail, lags),
                            "fama_macbeth": A.nw_mean(fm, lags), "ic_risk_return": A.nw_mean(ic_risk_ret, lags),
                            "decile_vol": {str(k): float(v) for k, v in dec.items()}}
    spread = q[5] - q[1]
    res["reward_validity"] = {"ic": A.nw_mean(ic_rew, lags), "ic_quant": A.nw_mean(ic_quant, lags),
                              "spread": A.nw_mean(spread, lags), "quintile_mean": {str(k): float(v) for k, v in q.mean().items()}}
    # added after the first run: a zero reward score is where ETFG has no quant score, so test the reward score
    # among scored funds only
    zero, qmiss = df.reward_score == 0, df.quant_total_score.isna()
    res["zero_reward"] = {"rows_zero": int(zero.sum()), "rows_quant_missing": int(qmiss.sum()), "rows_both": int((zero & qmiss).sum()),
                          "zero_without_missing": int((zero & ~qmiss).sum()), "missing_without_zero": int((qmiss & ~zero).sum())}
    ms = m[m.reward_score > 0]
    ic_scored, q_scored = A.ic(ms, "reward_score", "ret_next"), A.quintiles(ms, "reward_score", "ret_next")
    zero_vs = m.dropna(subset=["ret_next"]).groupby("month").apply(
        lambda x: x[x.reward_score > 0].ret_next.mean() - x[x.reward_score == 0].ret_next.mean(), include_groups=False)
    res["reward_scored"] = {"ic": A.nw_mean(ic_scored, lags), "spread": A.nw_mean(q_scored[5] - q_scored[1], lags),
                            "scored_minus_unscored": A.nw_mean(zero_vs, lags),
                            "share_scored_priced": float((m.dropna(subset=["ret_next"]).reward_score > 0).mean())}
    diff = sc.screen - sc.universe
    res["screen"] = {"excess": A.nw_mean(diff, lags), "screen_mean": float(sc.screen.mean()), "universe_mean": float(sc.universe.mean()),
                     "n_screen_mean": float(sc.n_screen.mean()), "n_mean": float(sc.n.mean()),
                     "screen_cum": float((1 + sc.screen).prod() - 1), "universe_cum": float((1 + sc.universe).prod() - 1)}

    rp, rv, wv = res["reproduce"], res["risk_validity"], res["reward_validity"]
    cl = {"c1": round(rp["risk"]["mean"], 2) == sub["risk_mean"] and round(rp["reward"]["mean"], 2) == sub["reward_mean"],
          "c2": round(rp["pearson_r"], 4) == sub["pearson_r"],
          "c3": rp["n_days"] == sub["trading_days"],
          "c4": rv["ic"]["mean"] > 0 and rv["ic"]["t"] > 2,
          "c5": rv["fama_macbeth"]["t"] > 2,
          "c6": wv["spread"]["t"] > 2,
          "c7": res["screen"]["excess"]["t"] > 2,
          "c8": res["composite"]["r2"] >= 0.8}
    res["claims"] = {k: {"text": cfg["claims"][k]["text"], "blind": cfg["claims"][k]["blind"], "holds": bool(v)} for k, v in cl.items()}

    f2, f3, f4 = (lambda x: f"{x:.2f}"), (lambda x: f"{x:.3f}"), (lambda x: f"{x:.4f}")
    pc = lambda x, d=1: f"{x:.{d}%}"
    qd = rp["quadrants"]
    res["tables"] = {
        "reproduce": {"columns": ["Number", "Paper", "This extract"], "rows": [
            {"Number": "ETF-days", "Paper": f"{sub['n_obs']:,}", "This extract": f"{rp['n_obs']:,}"},
            {"Number": "ETFs", "Paper": f"{sub['n_etfs']:,}", "This extract": f"{rp['n_etfs']:,}"},
            {"Number": "Trading days", "Paper": f"{sub['trading_days']}", "This extract": f"{rp['n_days']}"},
            {"Number": "Mean risk score", "Paper": f2(sub["risk_mean"]), "This extract": f2(rp["risk"]["mean"])},
            {"Number": "Median risk score", "Paper": f2(sub["risk_median"]), "This extract": f2(rp["risk"]["median"])},
            {"Number": "Mean reward score", "Paper": f2(sub["reward_mean"]), "This extract": f2(rp["reward"]["mean"])},
            {"Number": "Median reward score", "Paper": f2(sub["reward_median"]), "This extract": f2(rp["reward"]["median"])},
            {"Number": "Pooled Pearson correlation", "Paper": f4(sub["pearson_r"]), "This extract": f4(rp["pearson_r"])},
            {"Number": "Mean reward-to-risk, ratio of means", "Paper": f2(sub["rr_mean_paper"]), "This extract": f2(rp["rr_ratio_of_means"])},
            {"Number": "Mean reward-to-risk, mean of ratios", "Paper": f"{f2(sub['rr_mean_dashboard'])} (dashboard)", "This extract": f2(rp["rr_mean_of_ratios"])},
            {"Number": "Low reward / high risk", "Paper": pc(sub["q_low_reward_high_risk"]), "This extract": pc(qd["Low Reward / High Risk"])},
            {"Number": "High reward / low risk", "Paper": pc(sub["q_high_reward_low_risk"]), "This extract": pc(qd["High Reward / Low Risk"])},
            {"Number": "Mean volatility component", "Paper": f2(sub["component_means"]["risk_volatility"]), "This extract": f2(rp["component_means"]["risk_volatility"])},
            {"Number": "Top fund by reward-to-risk", "Paper": f"ZJPN {f3(sub['top_rr']['ZJPN'])}", "This extract": f"{next(iter(rp['top_rr']))} {f3(next(iter(rp['top_rr'].values())))}"}]},
        "validity": {"columns": ["Test", "Mean over months", "Newey-West t", "Months positive"], "rows": [
            {"Test": "Risk score vs next-month volatility (rank correlation)", "Mean over months": f3(rv["ic"]["mean"]), "Newey-West t": f2(rv["ic"]["t"]), "Months positive": pc(rv["ic"]["share_positive"], 0)},
            {"Test": "Trailing one-month volatility vs next-month volatility", "Mean over months": f3(rv["ic_trailing_vol"]["mean"]), "Newey-West t": f2(rv["ic_trailing_vol"]["t"]), "Months positive": pc(rv["ic_trailing_vol"]["share_positive"], 0)},
            {"Test": "Risk score, given trailing volatility (Fama-MacBeth slope)", "Mean over months": f4(rv["fama_macbeth"]["mean"]), "Newey-West t": f2(rv["fama_macbeth"]["t"]), "Months positive": pc(rv["fama_macbeth"]["share_positive"], 0)},
            {"Test": "Reward score vs next-month return (rank correlation)", "Mean over months": f3(wv["ic"]["mean"]), "Newey-West t": f2(wv["ic"]["t"]), "Months positive": pc(wv["ic"]["share_positive"], 0)},
            {"Test": "Quant total score vs next-month return (rank correlation)", "Mean over months": f3(wv["ic_quant"]["mean"]), "Newey-West t": f2(wv["ic_quant"]["t"]), "Months positive": pc(wv["ic_quant"]["share_positive"], 0)},
            {"Test": "Top minus bottom reward quintile, next-month return", "Mean over months": pc(wv["spread"]["mean"], 2), "Newey-West t": f2(wv["spread"]["t"]), "Months positive": pc(wv["spread"]["share_positive"], 0)},
            {"Test": "Reward score vs next-month return, scored funds only (added)", "Mean over months": f3(res["reward_scored"]["ic"]["mean"]), "Newey-West t": f2(res["reward_scored"]["ic"]["t"]), "Months positive": pc(res["reward_scored"]["ic"]["share_positive"], 0)},
            {"Test": "Top minus bottom reward quintile, scored funds only (added)", "Mean over months": pc(res["reward_scored"]["spread"]["mean"], 2), "Newey-West t": f2(res["reward_scored"]["spread"]["t"]), "Months positive": pc(res["reward_scored"]["spread"]["share_positive"], 0)},
            {"Test": "Reward-to-risk above 1.0 minus all ETFs, next-month return", "Mean over months": pc(res["screen"]["excess"]["mean"], 2), "Newey-West t": f2(res["screen"]["excess"]["t"]), "Months positive": pc(res["screen"]["excess"]["share_positive"], 0)}]},
        "tiers": {"columns": ["Risk tier", "Paper (approximate)", "This extract"], "rows": [
            {"Risk tier": k, "Paper (approximate)": pc(sub["tier_shares_approx"][k], 0), "This extract": pc(rp["tiers"][k])} for k in ["Low", "Medium", "High", "Very High"]]},
        "variance": {"columns": ["Score", "Share of variance from the date", "Share from the fund"], "rows": [
            {"Score": k, "Share of variance from the date": pc(v["date"]), "Share from the fund": pc(v["fund"])} for k, v in res["variance_shares"].items()]},
        "top_rr": {"columns": ["Ticker", "Mean reward-to-risk", "Paper"], "rows": [
            {"Ticker": k, "Mean reward-to-risk": f3(v), "Paper": f3(sub["top_rr"][k]) if k in sub["top_rr"] else ""} for k, v in rp["top_rr"].items()]},
        "claims": {"columns": ["Claim", "Statement", "Blind", "Result"], "rows": [
            {"Claim": k, "Statement": v["text"], "Blind": "yes" if v["blind"] else "no", "Result": "holds" if v["holds"] else "fails"} for k, v in res["claims"].items()]},
    }
    res["prose"] = {"n_claims": len(cl), "n_hold": int(sum(cl.values())),
                    "n_top_rr_match": sum(k in sub["top_rr"] for k in rp["top_rr"]),
                    "obs_over_etfs": rp["n_obs"] / rp["n_etfs"],
                    "decile_ratio": res["risk_validity"]["decile_vol"]["10"] / res["risk_validity"]["decile_vol"]["1"],
                    "q5": wv["quintile_mean"]["5"], "q1": wv["quintile_mean"]["1"]}
    res["figures"] = {"dist": G.distributions(df), "daily": G.daily_corr(res["correlations"]["daily"], rp["pearson_r"]),
                      "deciles": G.vol_deciles(dec), "quintiles": G.reward_quintiles(q), "screen": G.screen_path(sc),
                      "daily_mean": G.daily_mean_risk(res["daily_mean_risk"]["series"]),
                      "ic": G.ic_bars({"risk score vs volatility": ic_risk, "reward score vs return": ic_rew, "quant score vs return": ic_quant})}
    (ROOT / "reports" / "results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8", newline="\n")
    print(json.dumps({k: v["holds"] for k, v in res["claims"].items()}))


if __name__ == "__main__":
    main()

"""Figures for the ETFG score study, written to figures/ and docs/figures/."""
from __future__ import annotations

import shutil

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import vizstyle as V  # noqa: E402
from .config import ROOT  # noqa: E402

V.apply()


def _save(fig, name):
    p = ROOT / "figures" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(p)
    plt.close(fig)
    (ROOT / "docs" / "figures").mkdir(parents=True, exist_ok=True)
    shutil.copy(p, ROOT / "docs" / "figures" / name)
    return f"figures/{name}"


def distributions(df):
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.3), sharey=True)
    for ax, col, title in zip(axes, ["risk_total_score", "reward_score"], ["Red Diamond risk score", "Green Diamond reward score"]):
        ax.hist(df[col], bins=np.linspace(0, 10, 41), color=V.SERIES[0], weights=np.full(len(df), 100 / len(df)))
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("score")
    axes[0].set_ylabel("ETF-days, %")
    fig.suptitle("Score distributions across all ETF-days", fontsize=11, fontweight="semibold", y=1.03)
    return _save(fig, "fig1_distributions.png")


def daily_corr(daily: dict, pooled: float):
    s = pd.Series(daily)
    s.index = pd.to_datetime(s.index)
    fig, ax = plt.subplots(figsize=(7.5, 3.3))
    ax.plot(s.index, s.values, color=V.SERIES[0], lw=1.4, label="rank correlation across ETFs, each day")
    ax.axhline(pooled, color=V.SERIES[1], lw=1.2, ls="--", label="the paper's pooled Pearson correlation")
    ax.axhline(0, color=V.NEUTRAL, lw=0.8)
    ax.set_ylabel("correlation of risk and reward")
    ax.set_title("Risk and reward scores across ETFs, day by day")
    ax.legend(fontsize=8)
    return _save(fig, "fig2_daily_correlation.png")


def vol_deciles(dec):
    fig, ax = plt.subplots(figsize=(6.6, 3.5))
    ax.bar(dec.index, dec.values * 100, color=V.SERIES[0], width=0.65)
    ax.set_xticks(dec.index)
    ax.set_xlabel("risk score decile at month end (1 = lowest)")
    ax.set_ylabel("next-month volatility, % a year (median)")
    ax.set_title("Does a higher risk score mean a more volatile next month?")
    ax.grid(axis="x", visible=False)
    return _save(fig, "fig3_risk_deciles.png")


def reward_quintiles(q):
    m = q.mean() * 100
    se = q.std() / np.sqrt(len(q)) * 100
    fig, ax = plt.subplots(figsize=(6.4, 3.5))
    ax.bar(m.index.astype(int), m.values, color=V.SERIES[0], width=0.6)
    ax.errorbar(m.index.astype(int), m.values, yerr=1.96 * se.values, fmt="none", ecolor=V.INK, capsize=3, lw=1)
    ax.axhline(0, color=V.NEUTRAL, lw=0.8)
    ax.set_xlabel("reward score quintile at month end (1 = lowest)")
    ax.set_ylabel("next-month return, % (mean, 95% interval)")
    ax.set_title("Does a higher reward score mean a better next month?")
    ax.grid(axis="x", visible=False)
    return _save(fig, "fig4_reward_quintiles.png")


def screen_path(sc):
    idx = pd.PeriodIndex(sc.index, freq="M").to_timestamp("M") + pd.offsets.MonthEnd(1)
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    ax.plot(idx, ((1 + sc.screen).cumprod() - 1) * 100, color=V.SERIES[0], label="reward-to-risk above 1.0")
    ax.plot(idx, ((1 + sc.universe).cumprod() - 1) * 100, color=V.SERIES[1], label="all ETFs, equal weight")
    ax.set_ylabel("cumulative return, %")
    ax.set_title("The paper's screen against the whole universe")
    ax.legend(fontsize=8)
    return _save(fig, "fig5_screen.png")


def ic_bars(ics: dict):
    fig, axes = plt.subplots(1, len(ics), figsize=(9.5, 3.2), sharey=True)
    for ax, (title, s) in zip(axes, ics.items()):
        x = np.arange(len(s))
        ax.bar(x, s.values, color=[V.SERIES[0] if v >= 0 else V.SERIES[1] for v in s.values], width=0.8)
        ax.axhline(0, color=V.NEUTRAL, lw=0.8)
        ax.set_title(title, fontsize=9.5)
        ax.set_xticks(x[::6], [m for m in s.index[::6]], fontsize=7)
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("rank correlation, each month")
    fig.suptitle("Monthly rank correlation of each score with the next month", fontsize=11, fontweight="semibold", y=1.03)
    return _save(fig, "fig6_monthly_ic.png")


def daily_mean_risk(series: dict):
    s = pd.Series(series)
    s.index = pd.to_datetime(s.index)
    fig, ax = plt.subplots(figsize=(7.5, 3.3))
    ax.plot(s.index, s.values, color=V.SERIES[0], lw=1.6)
    ax.set_ylim(0, 10)
    ax.set_ylabel("mean risk score across all ETFs")
    ax.set_title("The risk score moves for every fund at once")
    return _save(fig, "fig7_daily_mean_risk.png")

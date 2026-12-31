"""Write reports/card.json, the portfolio card, from results.json. The thumbnail draws the daily average risk score
across all ETFs, so the card carries no typed number.

    python tools/make_card.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from render import load_context, render_text  # noqa: E402

DESC = ("An ETF score paper rebuilt after submission. Its numbers reproduce from the WRDS extract, but a zero reward turns "
        "out to be a missing score, {{results.variance_shares.risk_total_score.date:.0%}} of the risk score's variance is the date, "
        "and closed funds keep being scored. Against the next month, the risk score ranks volatility (rank correlation "
        "{{results.risk_validity.ic.mean:.2f}}) while the reward score has no power among scored funds. "
        "{{results.prose.n_hold}} of {{results.prose.n_claims}} registered claims hold.")


def thumb(res: dict) -> str:
    s = list(res["daily_mean_risk"]["series"].values())[::3]
    X = lambda i: 16 + i * 288 / (len(s) - 1)
    Y = lambda v: 146 - v * 12.5
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(s))
    return ('<svg viewBox="0 0 320 160" preserveAspectRatio="none">'
            '<text x="160" y="16" font-family="IBM Plex Mono,monospace" font-size="8.5" fill="rgba(20,30,20,.45)" '
            'text-anchor="middle">AVERAGE RISK SCORE ACROSS ALL ETFS, BY DAY</text>'
            '<line x1="16" y1="146" x2="304" y2="146" stroke="#9aa5b1" stroke-width="0.8"/>'
            f'<polyline points="{pts}" fill="none" stroke="#1F5C3E" stroke-width="1.8"/></svg>')


if __name__ == "__main__":
    ctx = load_context(ROOT)
    card = {"tag": "Course project",
            "title": "Do ETFG's Risk and Reward Scores Mean What Their Names Say?",
            "desc": render_text(DESC, ctx),
            "stack": ["Python", "WRDS", "statsmodels", "Panel data", "Factor testing"],
            "page": "projects/ftec-etf-risk-reward-scores.html",
            "thumb": thumb(ctx["results"])}
    out = ROOT / "reports" / "card.json"
    out.write_text(json.dumps(card, indent=1, ensure_ascii=False), encoding="utf-8")
    print(out.relative_to(ROOT))

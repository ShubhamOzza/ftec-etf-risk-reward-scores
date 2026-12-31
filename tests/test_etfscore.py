import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from etfscore import analysis as A

ROOT = Path(__file__).resolve().parents[1]


def test_quadrant_rule_matches_the_paper():
    q = A.quadrant(np.array([4.0, 6.0, 4.0, 6.0, 5.0]), np.array([6.0, 6.0, 4.0, 4.0, 5.0]), 5.0)
    assert list(q) == ["High Reward / Low Risk", "High Reward / High Risk", "Low Reward / Low Risk",
                       "Low Reward / High Risk", "High Reward / Low Risk"]


def test_newey_west_mean():
    r = A.nw_mean(np.ones(20) * 0.5 + np.r_[0.1, -0.1] .repeat(10), 3)
    assert r["mean"] == pytest.approx(0.5) and r["n"] == 20


def test_variance_shares_split_date_and_fund():
    days = pd.date_range("2024-01-01", periods=4)
    df = pd.DataFrame({"date": np.repeat(days, 3), "ticker": list("abc") * 4})
    df["only_date"] = np.repeat([1.0, 5.0, 1.0, 5.0], 3)
    df["only_fund"] = [1.0, 2.0, 9.0] * 4
    v = A.variance_shares(df, ["only_date", "only_fund"])
    assert v["only_date"]["date"] == pytest.approx(1.0) and v["only_date"]["fund"] == pytest.approx(0.0)
    assert v["only_fund"]["fund"] == pytest.approx(1.0) and v["only_fund"]["date"] == pytest.approx(0.0)


def test_quintiles_rank_within_month():
    m = pd.DataFrame({"month": ["2024-01"] * 10, "s": range(10), "y": np.arange(10) / 100})
    q = A.quintiles(m, "s", "y")
    assert q.iloc[0, 4] > q.iloc[0, 0]


@pytest.mark.skipif(not (ROOT / "reports" / "results.json").exists(), reason="run_all not run yet")
def test_documents_are_current():
    for tool in ("render.py", "make_notebook.py"):
        out = subprocess.run([sys.executable, str(ROOT / "tools" / tool), "--check"], capture_output=True, text=True)
        assert out.returncode == 0, out.stdout + out.stderr

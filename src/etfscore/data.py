"""Load the WRDS ETFG extract (checked against its registered SHA-256) and the cached prices."""
from __future__ import annotations

import hashlib

import pandas as pd

from .config import ROOT


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_scores(cfg: dict) -> pd.DataFrame:
    d = cfg["data"]
    f = ROOT / d["file"]
    if sha256(f) != d["sha256"]:
        raise ValueError(f"{f} is not the registered extract")
    cols = ["as_of_date", "composite_ticker"] + d["score_cols"] + d["components"]
    df = pd.read_csv(f, usecols=cols, parse_dates=["as_of_date"])
    return df.rename(columns={"composite_ticker": "ticker", "as_of_date": "date"}).sort_values(["ticker", "date"]).reset_index(drop=True)


def load_prices() -> pd.DataFrame:
    px = pd.read_parquet(ROOT / "data" / "prices.parquet")
    px.index = pd.to_datetime(px.index)
    return px.sort_index()

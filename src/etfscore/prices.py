"""Daily adjusted closes from yfinance for every ticker in the ETFG panel, cached in data/prices.parquet."""
from __future__ import annotations

import pandas as pd
import yfinance as yf

from .config import ROOT, load_config


def download(tickers: list[str], start: str, end: str, chunk: int = 200) -> pd.DataFrame:
    out = []
    for i in range(0, len(tickers), chunk):
        part = tickers[i:i + chunk]
        df = yf.download(part, start=start, end=end, auto_adjust=True, progress=False, threads=True)["Close"]
        if isinstance(df, pd.Series):
            df = df.to_frame(part[0])
        out.append(df)
        print(f"{i + len(part)} of {len(tickers)}", flush=True)
    return pd.concat(out, axis=1)


def main() -> None:
    cfg = load_config()
    f = ROOT / "data" / "prices.parquet"
    tick = sorted(pd.read_csv(ROOT / cfg["data"]["file"], usecols=["composite_ticker"]).composite_ticker.unique())
    px = download(tick, cfg["prices"]["start"], cfg["prices"]["end"])
    px.to_parquet(f)
    print(px.shape, int(px.notna().any().sum()), "tickers with prices")


if __name__ == "__main__":
    main()

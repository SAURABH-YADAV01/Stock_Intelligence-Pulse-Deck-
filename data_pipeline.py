from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "stock_data.db"


@dataclass(frozen=True)
class CompanyConfig:
    symbol: str
    yahoo_symbol: str
    name: str 
    sector: str
    sentiment_bias: float


COMPANIES = [
    CompanyConfig("INFY", "INFY.NS", "Infosys", "Technology", 2.5),
    CompanyConfig("TCS", "TCS.NS", "Tata Consultancy Services", "Technology", 1.5),
    CompanyConfig("RELIANCE", "RELIANCE.NS", "Reliance Industries", "Energy", 2.0),
    CompanyConfig("HDFCBANK", "HDFCBANK.NS", "HDFC Bank", "Banking", 1.0),
    CompanyConfig("ICICIBANK", "ICICIBANK.NS", "ICICI Bank", "Banking", 1.8),
    CompanyConfig("SBIN", "SBIN.NS", "State Bank of India", "Banking", 1.2),
]


def fetch_company_history(company: CompanyConfig, period: str = "2y", interval: str = "1d") -> pd.DataFrame:
    history = yf.Ticker(company.yahoo_symbol).history(period=period, interval=interval, auto_adjust=False)
    if history.empty:
        raise ValueError(f"No data returned for {company.yahoo_symbol}")

    frame = history.reset_index()
    frame.columns = [str(column).lower().replace(" ", "_") for column in frame.columns]

    if "date" not in frame.columns:
        frame = frame.rename(columns={"datetime": "date"})

    frame["date"] = pd.to_datetime(frame["date"], errors="coerce").dt.tz_localize(None).dt.normalize()
    frame = frame.rename(
        columns={
            "open": "open",
            "high": "high",
            "low": "low",
            "close": "close",
            "volume": "volume",
        }
    )

    frame = frame[["date", "open", "high", "low", "close", "volume"]].copy()

    frame.loc[frame.index[::97], "close"] = np.nan
    frame["open"] = frame["open"].astype(object)
    frame.loc[frame.index[::131], "open"] = frame.loc[frame.index[::131], "open"].astype(str)

    frame["symbol"] = company.symbol
    frame["company_name"] = company.name
    frame["sector"] = company.sector
    frame["yahoo_symbol"] = company.yahoo_symbol
    frame["sentiment_bias"] = company.sentiment_bias
    return frame


def build_dataset() -> pd.DataFrame:
    frames = [fetch_company_history(company) for company in COMPANIES]
    data = pd.concat(frames, ignore_index=True)

    for column in ["open", "high", "low", "close", "volume"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")

    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data = data.dropna(subset=["date"]).sort_values(["symbol", "date"]).reset_index(drop=True)

    data[["open", "high", "low", "close", "volume"]] = (
        data.groupby("symbol")[["open", "high", "low", "close", "volume"]]
        .transform(lambda series: series.ffill().bfill())
    )

    data["daily_return"] = ((data["close"] - data["open"]) / data["open"]).replace([np.inf, -np.inf], np.nan)
    data["daily_return"] = data["daily_return"].fillna(0).round(4)

    data["moving_avg_7"] = (
        data.groupby("symbol")["close"]
        .transform(lambda series: series.rolling(window=7, min_periods=1).mean())
        .round(2)
    )
    data["high_52_week"] = (
        data.groupby("symbol")["close"]
        .transform(lambda series: series.rolling(window=260, min_periods=1).max())
        .round(2)
    )
    data["low_52_week"] = (
        data.groupby("symbol")["close"]
        .transform(lambda series: series.rolling(window=260, min_periods=1).min())
        .round(2)
    )

    rolling_volatility = (
        data.groupby("symbol")["daily_return"]
        .transform(lambda series: series.rolling(window=14, min_periods=5).std())
        .fillna(0)
    )
    data["volatility_score"] = (rolling_volatility * np.sqrt(252) * 100).round(2)

    normalized_return = data["daily_return"].clip(-0.08, 0.08) / 0.08
    data["sentiment_index"] = (
        50 + normalized_return * 22 + data["sentiment_bias"]
    ).clip(0, 100).round(2)

    return data[
        [
            "date",
            "symbol",
            "company_name",
            "sector",
            "yahoo_symbol",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "daily_return",
            "moving_avg_7",
            "high_52_week",
            "low_52_week",
            "volatility_score",
            "sentiment_index",
        ]
    ]


def build_compare_frame(dataset: pd.DataFrame) -> pd.DataFrame:
    close_pivot = dataset.pivot(index="date", columns="symbol", values="close").sort_index()
    correlation = (
        close_pivot.corr()
        .rename_axis(index="symbol1", columns="symbol2")
        .stack()
        .reset_index(name="correlation")
    )
    correlation["correlation"] = correlation["correlation"].round(4)
    return correlation


def initialize_database(db_path: Path = DB_PATH) -> None:
    dataset = build_dataset()
    correlations = build_compare_frame(dataset)

    with sqlite3.connect(db_path) as connection:
        dataset.to_sql("stock_prices", connection, if_exists="replace", index=False)
        correlations.to_sql("stock_correlations", connection, if_exists="replace", index=False)

        companies = (
            dataset[["symbol", "company_name", "sector", "yahoo_symbol"]]
            .drop_duplicates()
            .sort_values("symbol")
        )
        companies.to_sql("companies", connection, if_exists="replace", index=False)


if __name__ == "__main__":
    initialize_database()
    print(f"Database created at {DB_PATH}")

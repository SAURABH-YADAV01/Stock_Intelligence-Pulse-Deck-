from __future__ import annotations

from .ai import describe_trend, describe_volatility, generate_groq_response
from .db import load_one, load_rows


def get_symbol_snapshot(symbol: str) -> dict | None:
    return load_one(
        """
        WITH recent AS (
            SELECT date, symbol, close, moving_avg_7, high_52_week, low_52_week,
                   volatility_score, sentiment_index,
                   LAG(close) OVER (PARTITION BY symbol ORDER BY date) AS previous_close
            FROM stock_prices
            WHERE symbol = ?
        ),
        ranked AS (
            SELECT *,
                   ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY date DESC) AS rn
            FROM recent
        ),
        summary AS (
            SELECT symbol, ROUND(AVG(close), 2) AS average_close
            FROM stock_prices
            WHERE symbol = ?
            GROUP BY symbol
        )
        SELECT ranked.symbol, ranked.date, ranked.close, ranked.moving_avg_7, ranked.high_52_week,
               ranked.low_52_week, ranked.volatility_score, ranked.sentiment_index,
               ranked.previous_close, summary.average_close
        FROM ranked
        JOIN summary ON summary.symbol = ranked.symbol
        WHERE ranked.rn = 1
        """,
        (symbol, symbol),
    )


def build_snapshot_payload(raw_snapshot: dict) -> dict:
    previous_close = raw_snapshot["previous_close"] or raw_snapshot["close"]
    change_pct = ((raw_snapshot["close"] - previous_close) / previous_close) * 100 if previous_close else 0
    distance_high = ((raw_snapshot["high_52_week"] - raw_snapshot["close"]) / raw_snapshot["high_52_week"]) * 100
    distance_low = ((raw_snapshot["close"] - raw_snapshot["low_52_week"]) / raw_snapshot["low_52_week"]) * 100
    return {
        **raw_snapshot,
        "change_pct": round(change_pct, 2),
        "distance_from_high": round(distance_high, 2),
        "distance_from_low": round(distance_low, 2),
    }


def get_companies() -> list[dict]:
    return load_rows(
        """
        SELECT symbol, company_name, sector, yahoo_symbol
        FROM companies
        ORDER BY symbol
        """
    )


def get_symbol_data(symbol: str, days: int) -> list[dict]:
    return load_rows(
        """
        SELECT date, symbol, company_name, open, high, low, close, volume,
               daily_return, moving_avg_7, high_52_week, low_52_week,
               volatility_score, sentiment_index
        FROM stock_prices
        WHERE symbol = ?
        ORDER BY date DESC
        LIMIT ?
        """,
        (symbol, days),
    )


def get_symbol_summary(symbol: str) -> dict | None:
    return load_one(
        """
        SELECT symbol,
               MIN(low_52_week) AS low_52_week,
               MAX(high_52_week) AS high_52_week,
               ROUND(AVG(close), 2) AS average_close,
               ROUND(AVG(volatility_score), 2) AS average_volatility_score,
               ROUND(AVG(sentiment_index), 2) AS average_sentiment_index
        FROM stock_prices
        WHERE symbol = ?
        GROUP BY symbol
        """,
        (symbol,),
    )


def compare_symbols(symbol1: str, symbol2: str) -> dict | None:
    performance = load_rows(
        """
        WITH ranked AS (
            SELECT date, symbol, close,
                   FIRST_VALUE(close) OVER (
                       PARTITION BY symbol ORDER BY date
                   ) AS first_close
            FROM stock_prices
            WHERE symbol IN (?, ?)
        )
        SELECT date, symbol, close,
               ROUND(((close - first_close) / first_close) * 100, 2) AS performance_pct
        FROM ranked
        ORDER BY date
        """,
        (symbol1, symbol2),
    )
    if not performance:
        return None

    correlation = load_one(
        """
        SELECT correlation
        FROM stock_correlations
        WHERE symbol1 = ? AND symbol2 = ?
        """,
        (symbol1, symbol2),
    )

    return {
        "symbol1": symbol1,
        "symbol2": symbol2,
        "correlation": correlation["correlation"] if correlation else None,
        "data": performance,
    }


def get_market_overview() -> dict:
    movers = load_rows(
        """
        WITH daily AS (
            SELECT date, symbol, company_name, sector, close,
                   LAG(close) OVER (PARTITION BY symbol ORDER BY date) AS previous_close,
                   sentiment_index, volatility_score
            FROM stock_prices
        ),
        ranked AS (
            SELECT *,
                   ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY date DESC) AS rn
            FROM daily
        )
        SELECT symbol, company_name, sector, close, previous_close,
               ROUND(((close - previous_close) / previous_close) * 100, 2) AS daily_change_pct,
               sentiment_index, volatility_score
        FROM ranked
        WHERE rn = 1
        ORDER BY daily_change_pct DESC
        """
    )
    return {
        "top_gainers": movers[:3],
        "top_losers": list(reversed(movers[-3:])),
        "market_board": movers,
    }


def get_insights(symbol: str) -> dict | None:
    raw_snapshot = get_symbol_snapshot(symbol)
    if not raw_snapshot:
        return None

    snapshot = build_snapshot_payload(raw_snapshot)
    return {
        "symbol": symbol,
        "signal": describe_trend(snapshot["change_pct"]),
        "volatility_label": describe_volatility(snapshot["volatility_score"]),
        "snapshot": snapshot,
        "narrative": (
            f"{symbol} closed at {snapshot['close']:.2f}, which is {snapshot['change_pct']:.2f}% versus the prior session. "
            f"The stock is {'above' if snapshot['close'] >= snapshot['moving_avg_7'] else 'below'} its 7-day moving average "
            f"of {snapshot['moving_avg_7']:.2f} and remains {snapshot['distance_from_high']:.2f}% below the rolling 52-week high."
        ),
        "bullets": [
            f"Sentiment index stands at {snapshot['sentiment_index']:.2f}.",
            f"Volatility score is {snapshot['volatility_score']:.2f}, which reads as {describe_volatility(snapshot['volatility_score'])}.",
            f"The price is {snapshot['distance_from_low']:.2f}% above the rolling 52-week low.",
        ],
    }


def get_assistant_response(symbol: str, question: str) -> dict | None:
    raw_snapshot = get_symbol_snapshot(symbol)
    if not raw_snapshot:
        return None

    snapshot = build_snapshot_payload(raw_snapshot)
    return {
        "symbol": symbol,
        "question": question,
        "response": generate_groq_response(symbol, question, snapshot),
        "snapshot": snapshot,
    }

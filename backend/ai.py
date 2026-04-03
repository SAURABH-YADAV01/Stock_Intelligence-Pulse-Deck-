from __future__ import annotations

import os

try:
    from groq import Groq
except Exception:
    Groq = None

from .db import load_rows


def get_groq_client() -> Groq | None:
    api_key = os.environ.get("GROQ_API_KEY")
    if Groq is None or not api_key or api_key == "your_api_key_here":
        return None
    return Groq(api_key=api_key)


def describe_trend(change_pct: float) -> str:
    if change_pct >= 4:
        return "breaking into a strong upward burst"
    if change_pct >= 1.5:
        return "holding a positive short-term trend"
    if change_pct <= -4:
        return "under heavy short-term pressure"
    if change_pct <= -1.5:
        return "slipping into a short-term pullback"
    return "moving sideways with limited conviction"


def describe_volatility(score: float) -> str:
    if score >= 28:
        return "high-volatility"
    if score >= 18:
        return "active but manageable"
    return "relatively stable"


def generate_ai_response(question: str, snapshot: dict) -> dict:
    prompt = (question or "").strip().lower()
    close_price = snapshot["close"]
    change_pct = snapshot["change_pct"]
    avg_close = snapshot["average_close"]
    ma7 = snapshot["moving_avg_7"]
    volatility = snapshot["volatility_score"]
    sentiment = snapshot["sentiment_index"]
    distance_high = snapshot["distance_from_high"]
    distance_low = snapshot["distance_from_low"]

    if "risk" in prompt or "safe" in prompt or "volatile" in prompt:
        headline = f"{snapshot['symbol']} carries a {describe_volatility(volatility)} profile right now."
        answer = (
            f"The 14-day volatility score is {volatility:.2f}, while sentiment is {sentiment:.2f}. "
            f"The stock is {change_pct:.2f}% away from yesterday's close and sits "
            f"{distance_high:.2f}% below its rolling 52-week high."
        )
    elif "compare" in prompt or "better" in prompt:
        headline = f"{snapshot['symbol']} is currently {describe_trend(change_pct)}."
        answer = (
            f"Against its own recent baseline, the price is {'above' if close_price >= ma7 else 'below'} the 7-day average "
            f"({ma7:.2f}) and {'above' if close_price >= avg_close else 'below'} the full-period average close ({avg_close:.2f}). "
            f"This suggests {'near-term momentum' if close_price >= ma7 else 'a softer setup'} rather than a long-term breakout call."
        )
    elif "support" in prompt or "resistance" in prompt or "level" in prompt:
        headline = f"{snapshot['symbol']} is trading between a clear local support and resistance zone."
        answer = (
            f"Support is forming near the 7-day average around {ma7:.2f}, while the rolling 52-week high near "
            f"{snapshot['high_52_week']:.2f} acts as a major resistance reference. The stock is "
            f"{distance_low:.2f}% above its rolling 52-week low."
        )
    else:
        headline = f"{snapshot['symbol']} is {describe_trend(change_pct)}."
        answer = (
            f"Latest close is {close_price:.2f}. That puts the stock {'above' if close_price >= ma7 else 'below'} its 7-day average "
            f"of {ma7:.2f}, with sentiment at {sentiment:.2f} and volatility at {volatility:.2f}. "
            f"It remains {distance_high:.2f}% below the 52-week high."
        )

    return {
        "headline": headline,
        "answer": answer,
        "follow_ups": [
            "Ask about risk level",
            "Ask for support/resistance",
            "Ask whether momentum is improving",
        ],
    }


def build_recent_context(symbol: str, days: int = 30) -> str:
    rows = load_rows(
        """
        SELECT date, close, daily_return, moving_avg_7, volatility_score, sentiment_index
        FROM stock_prices
        WHERE symbol = ?
        ORDER BY date DESC
        LIMIT ?
        """,
        (symbol, days),
    )
    lines = []
    for row in reversed(rows):
        lines.append(
            f"{row['date'][:10]} close={row['close']:.2f}, daily_return={row['daily_return']:.4f}, "
            f"ma7={row['moving_avg_7']:.2f}, vol={row['volatility_score']:.2f}, sentiment={row['sentiment_index']:.2f}"
        )
    return "\n".join(lines)


def generate_groq_response(symbol: str, question: str, snapshot: dict) -> dict:
    client = get_groq_client()
    if client is None:
        fallback = generate_ai_response(question, snapshot)
        fallback["mode"] = "fallback"
        fallback["note"] = "Set GROQ_API_KEY to enable the real Groq copilot."
        return fallback

    model = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
    context = build_recent_context(symbol)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a financial dashboard copilot. Answer clearly and concisely using only the supplied stock data. "
                    "Do not give financial advice, certainty, or unsupported claims. Mention concrete metrics from the context."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Selected stock: {symbol}\n"
                    f"Latest close: {snapshot['close']:.2f}\n"
                    f"Previous-day change: {snapshot['change_pct']:.2f}%\n"
                    f"7-day moving average: {snapshot['moving_avg_7']:.2f}\n"
                    f"Average close: {snapshot['average_close']:.2f}\n"
                    f"52-week high: {snapshot['high_52_week']:.2f}\n"
                    f"52-week low: {snapshot['low_52_week']:.2f}\n"
                    f"Distance from 52-week high: {snapshot['distance_from_high']:.2f}%\n"
                    f"Distance from 52-week low: {snapshot['distance_from_low']:.2f}%\n"
                    f"Volatility score: {snapshot['volatility_score']:.2f}\n"
                    f"Sentiment index: {snapshot['sentiment_index']:.2f}\n\n"
                    f"Recent 30-session context:\n{context}\n\n"
                    f"User question: {question}"
                ),
            },
        ],
    )
    answer_text = (response.choices[0].message.content or "").strip()
    if not answer_text:
        answer_text = "I could not generate a response from the model."

    first_sentence = answer_text.split(".")[0].strip()
    headline = first_sentence if first_sentence else f"{symbol} copilot response"
    return {
        "headline": headline,
        "answer": answer_text,
        "follow_ups": [
            "Ask about risk level",
            "Ask about momentum",
            "Ask about support and resistance",
        ],
        "mode": "groq",
        "note": f"Model: {model}",
    }

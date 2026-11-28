from datetime import date, datetime, timedelta
import logging
import os
from pathlib import Path

import pandas as pd
import yfinance as yf
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.calculations import calculate_return, moving_average
from app.llm import generate_summary
from app.summary import validate_summary

BASE = Path(__file__).parent
PERIODS = {"1mo": 30, "3mo": 90, "6mo": 180, "1y": 365, "2y": 730, "5y": 1825}
app = FastAPI(title="Stock Lens", version="1.0.0")
logger = logging.getLogger(__name__)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "stock-lens"}

@app.get("/api/stock")
def stock(ticker: str = Query(..., min_length=1, max_length=20), period: str = Query("1y")):
    ticker = ticker.strip().upper()
    if period not in PERIODS:
        raise HTTPException(400, "Unsupported date range.")
    if not ticker.replace(".", "").replace("-", "").isalnum():
        raise HTTPException(400, "Ticker may contain letters, numbers, dots, and hyphens only.")
    try:
        end = date.today() + timedelta(days=1)
        start = date.today() - timedelta(days=PERIODS[period])
        frame = yf.download(ticker, start=start.isoformat(), end=end.isoformat(), auto_adjust=False,
                            progress=False, threads=False, timeout=15)
        if frame.empty:
            raise HTTPException(404, f"No data found for '{ticker}'. Check the ticker symbol.")
        close = frame["Close"]
        if isinstance(close, pd.DataFrame):
            close = close.iloc[:, 0]
        close = close.dropna()
        if len(close) < 2:
            raise HTTPException(422, "Not enough price observations to analyze.")
        values = [round(float(value), 4) for value in close.tolist()]
        returns = close.pct_change().dropna()
        try:
            currency = yf.Ticker(ticker).fast_info.get("currency", "")
        except Exception:
            currency = ""
        return {
            "ticker": ticker, "period": period, "currency": currency,
            "as_of": datetime.now().astimezone().isoformat(),
            "data": [{"date": index.strftime("%Y-%m-%d"), "close": value}
                     for index, value in zip(close.index, values)],
            "stats": {
                "latest": values[-1],
                "change_pct": round((values[-1] / values[0] - 1) * 100, 2),
                "volatility_pct": round(float(returns.std() * (252 ** 0.5) * 100), 2),
                "high": max(values), "low": min(values), "observations": len(values),
            },
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"Market data request failed ({type(exc).__name__}).") from exc


def fetch_stock_data(symbol, period):
    frame = yf.download(symbol, period=period, auto_adjust=False,
                        progress=False, threads=False, timeout=15)
    if frame.empty:
        raise ValueError("No market data")
    close = frame["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    values = [float(value) for value in close.dropna().tolist()]
    return {"closes": values}


def llm_post(url, headers, json, timeout):
    raise RuntimeError("LLM HTTP client is not configured")


_default_llm_post = llm_post


@app.get("/api/analyze")
def analyze(symbol: str = Query(..., min_length=1, max_length=20),
            period: str = Query("1y")):
    symbol = symbol.strip().upper()
    if period not in PERIODS:
        raise HTTPException(400, "Unsupported date range.")
    if not symbol.replace(".", "").replace("-", "").isalnum():
        raise HTTPException(400, "Ticker may contain letters, numbers, dots, and hyphens only.")

    try:
        data = fetch_stock_data(symbol, period)
        closes = data["closes"]
        return_rate = calculate_return(closes)
        average = moving_average(closes, 1)[-1]
        analysis = {
            "symbol": symbol,
            "latest_price": closes[-1],
            "return_rate": return_rate,
            "moving_average": average,
            "trend": "상승" if return_rate > 0 else "하락",
        }
        llm_counters = {"llm_calls": 0, "llm_failures": 0, "fallbacks": 0}
        api_key = os.getenv("FACTCHAT_API_KEY")
        if not api_key and llm_post is not _default_llm_post:
            api_key = "injected"
        llm_summary = generate_summary(analysis, api_key, llm_post, llm_counters)
        summary_counters = {"discarded": 0}
        summary = validate_summary({"summary": llm_summary}, analysis, summary_counters)
        used_fallback = llm_counters["fallbacks"] > 0 or summary_counters["discarded"] > 0
        return {
            "symbol": symbol,
            "return_rate": return_rate,
            "moving_average": average,
            "summary": summary,
            "used_fallback": used_fallback,
        }
    except HTTPException:
        raise
    except Exception as exc:
        api_key = os.getenv("FACTCHAT_API_KEY")
        detail = str(exc)
        if api_key:
            detail = detail.replace(api_key, "[REDACTED]")
        logger.error("Stock analysis failed (%s): %s", type(exc).__name__, detail)
        raise HTTPException(502, "Stock analysis failed.") from exc

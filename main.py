# THIS FILE IS UNDER DEVELOPEMENT, PLEASE DON'T REFER IT, IT IS USED FOR THE WEB PAGE DEVELOPEMENT.

import yfinance as yf
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

from schemas import (
    ChatRequest, ChatResponse,
    StockPriceResponse, HistoricalDataResponse, OHLCPoint,
    FundamentalsResponse, MutualFundResponse, HealthResponse,
)
from agent import chat, chat_stream
from utils import normalise_symbol

import requests
from portfolio import add_stock, calculate_portfolio_value


# ── App Setup ─────────────────────────────────────────────────────────────────

app = FastAPI(
    title="FinBot – Indian Stock Market AI",
    description=(
        "Agentic RAG chatbot for Indian financial markets. "
        "Powered by LangGraph + llama3 (Ollama). "
        "Data: yfinance (NSE/BSE) + MFapi.in (Mutual Funds)."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/", response_model=HealthResponse, tags=["Health"])
def root():
    return HealthResponse(
        status="ok",
        llm_model="Groq API",
        message="FinBot is running. Visit /docs for the full API."
    )


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health():
    return HealthResponse(
        status="ok",
        llm_model="Groq API",
        message="All systems operational."
    )

# ── portfolio add ──────────────────────────────────────────────────────────────────────
from schemas import PortfolioRequest

@app.post("/portfolio/add")
def add_to_portfolio(req: PortfolioRequest):
    add_stock(req.user_id, req.symbol, req.qty, req.buy_price)
    return {"message": "Stock added"}


@app.get("/portfolio/{user_id}")
def portfolio_api(user_id: str):
    return calculate_portfolio_value(user_id)


# ── Chat ──────────────────────────────────────────────────────────────────────

@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
def chat_endpoint(req: ChatRequest):

    import traceback
    try:
        reply = chat(req.message, thread_id=req.thread_id)
        return ChatResponse(reply=reply, thread_id=req.thread_id)
    except Exception as e:
        print(f"[/chat ERROR]\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat/stream", tags=["Chat"])
def chat_stream_endpoint(req: ChatRequest):

    def event_generator():
        try:
            for token in chat_stream(req.message, thread_id=req.thread_id):
                # Escape newlines so SSE framing stays intact
                safe = token.replace("\n", "\\n")
                yield f"data: {safe}\n\n"
        except Exception as e:
            yield f"data: [ERROR] {str(e)}\n\n"
        finally:
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",     # disable nginx buffering
            "Access-Control-Allow-Origin": "*",
        },
    )


# ── Stock Endpoints ───────────────────────────────────────────────────────────

@app.get("/stock/price/{symbol}", response_model=StockPriceResponse, tags=["Stocks"])
def stock_price(symbol: str):

    try:
        sym    = normalise_symbol(symbol)
        info   = yf.Ticker(sym).info
        price  = info.get("currentPrice") or info.get("regularMarketPrice")
        prev   = info.get("previousClose") or info.get("regularMarketPreviousClose")

        if not price:
            raise HTTPException(status_code=404, detail=f"Symbol '{symbol}' not found.")

        change     = round(price - prev, 2) if prev else 0.0
        change_pct = round((change / prev) * 100, 2) if prev else 0.0

        return StockPriceResponse(
            symbol=sym,
            name=info.get("longName", sym),
            current_price=price,
            change=change,
            change_pct=change_pct,
            volume=info.get("volume", 0),
            market_cap=info.get("marketCap"),
            currency=info.get("currency", "INR"),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stock/history/{symbol}", response_model=HistoricalDataResponse, tags=["Stocks"])
def stock_history(symbol: str, period: str = "6mo"):

    # ── Unified period → (yf_period, yf_interval) resolver ──────────────────
    # Accepts both human aliases ("6m", "1year") AND native yfinance values ("6mo", "1y")
    RESOLVE = {
        # human aliases
        "1d":    ("1d",  "5m"),
        "1day":  ("1d",  "5m"),
        "1w":    ("5d",  "15m"),
        "1week": ("5d",  "15m"),
        "week":  ("5d",  "15m"),
        "1m":    ("1mo", "1d"),
        "1month":("1mo", "1d"),
        "month": ("1mo", "1d"),
        "3m":    ("3mo", "1d"),
        "3month":("3mo", "1d"),
        "6m":    ("6mo", "1d"),
        "6month":("6mo", "1d"),
        "1y":    ("1y",  "1wk"),
        "1year": ("1y",  "1wk"),
        "year":  ("1y",  "1wk"),
        "5y":    ("5y",  "1mo"),
        "5year": ("5y",  "1mo"),
        # native yfinance values passed directly from Streamlit
        "5d":    ("5d",  "15m"),
        "1mo":   ("1mo", "1d"),
        "3mo":   ("3mo", "1d"),
        "6mo":   ("6mo", "1d"),
        "2y":    ("2y",  "1wk"),
        "10y":   ("10y", "1mo"),
        "ytd":   ("ytd", "1d"),
        "max":   ("max", "1mo"),
    }

    try:
        sym = normalise_symbol(symbol)
        key = period.lower().strip()
        yf_period, yf_interval = RESOLVE.get(key, ("6mo", "1d"))  # safe default

        df = yf.Ticker(sym).history(period=yf_period, interval=yf_interval)

        if df.empty:
            raise HTTPException(
                status_code=404,
                detail=f"No data returned for '{symbol}' (period={yf_period}, interval={yf_interval}). "
                       f"Market may be closed or symbol not found on NSE."
            )

        # Safe timezone strip — handles both tz-aware and tz-naive indexes
        if hasattr(df.index, "tzinfo") and df.index.tzinfo is not None:
            df.index = df.index.tz_convert("Asia/Kolkata").tz_localize(None)

        data = [
            OHLCPoint(
                date=str(ts)[:16],
                open=round(float(row["Open"]),   2),
                high=round(float(row["High"]),   2),
                low= round(float(row["Low"]),    2),
                close=round(float(row["Close"]), 2),
                volume=int(row["Volume"]),
            )
            for ts, row in df.iterrows()
            if not any(
                (hasattr(v, "__float__") and __import__("math").isnan(float(v)))
                for v in [row["Open"], row["High"], row["Low"], row["Close"]]
            )
        ]

        if not data:
            raise HTTPException(status_code=404, detail=f"All OHLC rows were NaN for '{symbol}'.")

        return HistoricalDataResponse(symbol=sym, period=period, data=data)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"History error for '{symbol}': {str(e)}")


@app.get("/stock/fundamentals/{symbol}", response_model=FundamentalsResponse, tags=["Stocks"])
def stock_fundamentals(symbol: str):
    """
    Get company fundamentals: P/E, EPS, ROE, dividends, sector, etc.
    Symbol: TCS, HDFCBANK, WIPRO, etc.
    """
    try:
        sym    = normalise_symbol(symbol)
        # Always use ticker.info — fast_info is a lightweight object that
        # does NOT carry sector, P/E, EPS, 52-week range, etc.
        info   = yf.Ticker(sym).info

        if not info or not info.get("regularMarketPrice") and not info.get("currentPrice"):
            raise HTTPException(status_code=404, detail=f"Symbol '{symbol}' not found or no data returned.")

        return FundamentalsResponse(
            symbol=sym,
            name=info.get("longName", sym),
            sector=info.get("sector") or "N/A",
            industry=info.get("industry") or "N/A",
            pe_ratio=info.get("trailingPE"),
            eps=info.get("trailingEps"),
            dividend_yield=info.get("dividendYield"),
            market_cap=info.get("marketCap"),
            week_52_high=info.get("fiftyTwoWeekHigh"),
            week_52_low=info.get("fiftyTwoWeekLow"),
            description=(info.get("longBusinessSummary", "")[:500] or None),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Mutual Fund Endpoints ─────────────────────────────────────────────────────

@app.get("/mf/search", tags=["Mutual Funds"])
def mf_search(q: str):

    try:
        url  = f"https://api.mfapi.in/mf/search?q={q.replace(' ', '%20')}"
        resp = requests.get(url, timeout=10)
        return resp.json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/mf/nav/{scheme_code}", tags=["Mutual Funds"])
def mf_nav(scheme_code: str):

    try:
        url  = f"https://api.mfapi.in/mf/{scheme_code}"
        resp = requests.get(url, timeout=10)
        data = resp.json()
        if not data.get("data"):
            raise HTTPException(status_code=404, detail="Scheme not found.")
        return data
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


#  SIP Calculator 

@app.get("/sip/calculate", tags=["SIP Calculator"])
def sip_calculate(monthly_amount: float, annual_return_pct: float, years: int):

    try:
        r = (annual_return_pct / 100) / 12
        n = years * 12
        fv = (
            monthly_amount * n if r == 0
            else monthly_amount * (((1 + r) ** n - 1) / r) * (1 + r)
        )
        invested    = monthly_amount * n
        wealth_gain = fv - invested

        return {
            "monthly_amount": monthly_amount,
            "annual_return_pct": annual_return_pct,
            "years": years,
            "total_months": n,
            "total_invested": round(invested, 2),
            "estimated_corpus": round(fv, 2),
            "wealth_gain": round(wealth_gain, 2),
            "absolute_return_pct": round((wealth_gain / invested) * 100, 2),
            "disclaimer": "Estimated based on constant returns. Actual results may vary.",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Sentiment ─────────────────────────────────────────────────────────────────

from sentiment import get_stock_sentiment

@app.get("/sentiment/{symbol}", tags=["Sentiment"])
def sentiment(symbol: str, max_news: int = 10):

    try:
        result = get_stock_sentiment(symbol, max_news=min(max_news, 20))
        return result
    except Exception as e:
        import traceback
        print(f"[/sentiment ERROR]\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

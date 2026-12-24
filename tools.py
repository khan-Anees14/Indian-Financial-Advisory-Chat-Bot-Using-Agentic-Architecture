import re
import requests
import yfinance as yf
from datetime import datetime, timedelta
from langchain_core.tools import tool

from utils import normalise_symbol, fmt_num


# ----------------- Helper ------------------------------------
PERIOD_MAP = {
    "1d": "1d", "1day": "1d",
    "1w": "5d", "1week": "5d", "week": "5d",
    "1m": "1mo", "1month": "1mo", "month": "1mo",
    "3m": "3mo", "3month": "3mo",
    "6m": "6mo", "6month": "6mo",
    "1y": "1y",  "1year": "1y",  "year": "1y",
    "5y": "5y",  "5year": "5y",
}

INTERVAL_MAP = {
    "1d": "5m",    # intraday → 5-min candles
    "5d": "15m",
    "1mo": "1d",
    "3mo": "1d",
    "6mo": "1d",
    "1y": "1wk",
    "5y": "1mo",
}


# ----------------- Tool 1: Latest Stock Price ------------------------------------
@tool
def get_stock_price(symbol: str) -> str:
    """
    Get the latest market price and key stats for an NSE/BSE stock.

    Fetches the current trading price, price change vs previous close,
    volume, market cap, and 52-week high/low for the given stock symbol.
    The symbol is automatically normalised to Yahoo Finance NSE format
    (e.g. 'TCS' → 'TCS.NS').

    Args:
        symbol: NSE/BSE stock ticker without exchange suffix.
                Examples: 'TCS', 'RELIANCE', 'HDFCBANK', 'WIPRO', 'INFY'

    Returns:
        A formatted string with current price, change (₹ and %), volume,
        market cap in Crores, and 52-week high/low range.
        Returns an error message string if the symbol is not found.

    Example:
        get_stock_price("TCS")
        get_stock_price("HDFCBANK")
    """
    try:
        sym = normalise_symbol(symbol)
        ticker = yf.Ticker(sym)
        info = ticker.info

        price = info.get("currentPrice") or info.get("regularMarketPrice")
        prev = info.get("previousClose") or info.get("regularMarketPreviousClose")

        if not price:
            return f"Could not fetch price for '{symbol}'. Check the symbol (e.g. use 'TCS', 'RELIANCE')."

        change = round(price - prev, 2) if prev else 0
        change_pct = round((change / prev) * 100, 2) if prev else 0
        direction = "▲" if change >= 0 else "▼"

        lines = [
            f"📈 {info.get('longName', sym)} ({sym})",
            f"Price       : ₹{fmt_num(price)} {direction} {abs(change)} ({abs(change_pct)}%)",
            f"Prev Close  : {fmt_num(prev)}",
            f"Volume      : {info.get('volume', 'N/A'):,}" if isinstance(info.get('volume'), int) else f"Volume     : {info.get('volume', 'N/A')}",
            f"Market Cap  : {fmt_num(info.get('marketCap', 0) / 1e7, 0)} Cr" if info.get('marketCap') else "Market Cap  :N/A",
            f"52W High    : {fmt_num(info.get('fiftyTwoWeekHigh'))}",
            f"52W Low     : {fmt_num(info.get('fiftyTwoWeekLow'))}",
        ]
        return "\n".join(lines)

    except Exception as e:
        return f"Error fetching price for '{symbol}: {str(e)}"


# ----------------- Tool 2: Historical OHLC Data ------------------------------------

@tool
def get_historical_data(symbol: str, period: str = "1m") -> str:
    """
    Get OHLCV (candlestick) historical price data for an NSE/BSE stock.

    Returns the last 10 candles of Open, High, Low, Close, and Volume data
    for the requested period. The candle interval is automatically selected
    based on the period (e.g. intraday uses 5-min candles, yearly uses weekly).

    Args:
        symbol: NSE/BSE stock ticker. Examples: 'TCS', 'RELIANCE', 'NIFTY50'
        period: Time range for the data. Accepted values:
                '1d' / '1day'           → last 1 day   (5-min candles)
                '1w' / '1week' / 'week' → last 5 days  (15-min candles)
                '1m' / '1month'         → last 1 month (daily candles)
                '3m' / '3month'         → last 3 months (daily candles)
                '6m' / '6month'         → last 6 months (daily candles)
                '1y' / '1year' / 'year' → last 1 year  (weekly candles)
                '5y' / '5year'          → last 5 years (monthly candles)
                Default: '1m'

    Returns:
        A formatted ASCII table showing the last 10 candles with date,
        open, high, low, close, and volume. Also includes total candle count.
        Returns an error message string if the symbol or period is invalid.

    Example:
        get_historical_data("INFY", "6m")
        get_historical_data("RELIANCE", "1y")
    """
    try:
        sym    = normalise_symbol(symbol)
        period = period.lower().strip()
        yf_period   = PERIOD_MAP.get(period, "1mo")
        yf_interval = INTERVAL_MAP.get(yf_period, "1d")

        ticker = yf.Ticker(sym)
        df = ticker.history(period=yf_period, interval=yf_interval)

        if df.empty:
            return f"No historical data found for '{symbol}' over period '{period}'."

        df.index = df.index.tz_localize(None) if df.index.tzinfo else df.index

        recent = df.tail(10)[["Open", "High", "Low", "Close", "Volume"]].round(2)
        rows   = [f"{'Date':<22} {'Open':>8} {'High':>8} {'Low':>8} {'Close':>8} {'Volume':>12}"]
        rows.append("-" * 75)
        for ts, row in recent.iterrows():
            date_str = str(ts)[:16]
            rows.append(
                f"{date_str:<22} {row['Open']:>8.2f} {row['High']:>8.2f} "
                f"{row['Low']:>8.2f} {row['Close']:>8.2f} {int(row['Volume']):>12,}"
            )

        summary = (
            f"Historical data for {sym} | Period: {period} | Interval: {yf_interval}\n"
            f"Total candles: {len(df)}\n\n"
            + "\n".join(rows)
        )
        return summary

    except Exception as e:
        return f"Error fetching historical data for '{symbol}': {str(e)}"


# ── Tool 3: Company Fundamentals ──────────────────────────────────────────────

@tool
def get_fundamentals(symbol: str) -> str:
    """
    Get detailed company fundamentals and financial ratios for an NSE stock.

    Returns a comprehensive snapshot of the company's financial health,
    covering valuation ratios, profitability metrics, risk indicators,
    dividend details, and a brief business description. Useful for
    fundamental analysis before making investment decisions.

    Args:
        symbol: NSE stock ticker. Examples: 'TCS', 'HDFCBANK', 'WIPRO', 'INFY'

    Returns:
        A formatted report with the following sections:
        - Valuation  : Market Cap, P/E, Forward P/E, EPS, Price/Book
        - Returns & Risk : Beta, ROE, ROA, Debt/Equity ratio
        - Dividends  : Dividend Yield, Payout Ratio
        - 52-Week    : 52-week high and low prices
        - About      : First 400 characters of the business description

    Example:
        get_fundamentals("TCS")
        get_fundamentals("RELIANCE")
    """
    try:
        sym  = normalise_symbol(symbol)
        # Always use .info — never fast_info, which lacks PE, EPS, sector etc.
        info = yf.Ticker(sym).info

        if not info:
            return f"No data returned for '{symbol}'. Please check the symbol."

        # ── helper: safe percentage formatter ─────────────────────────────
        def pct(key):
            val = info.get(key)
            return f"{fmt_num(val * 100)}%" if val is not None else "N/A"

        name = info.get("longName") or sym
        mc   = info.get("marketCap")

        lines = [
            f"🏢 {name} ({sym})",
            f"Sector          : {info.get('sector') or 'N/A'}",
            f"Industry        : {info.get('industry') or 'N/A'}",
            f"",
            f"── Valuation ──────────────────────",
            f"Market Cap      : ₹{fmt_num(mc / 1e7, 0)} Cr" if mc else "Market Cap      : N/A",
            f"P/E Ratio       : {fmt_num(info.get('trailingPE'))}",
            f"Forward P/E     : {fmt_num(info.get('forwardPE'))}",
            f"EPS (TTM)       : ₹{fmt_num(info.get('trailingEps'))}",
            f"Price/Book      : {fmt_num(info.get('priceToBook'))}",
            f"",
            f"── Returns & Risk ──────────────────",
            f"Beta            : {fmt_num(info.get('beta'))}",
            f"ROE             : {pct('returnOnEquity')}",
            f"ROA             : {pct('returnOnAssets')}",
            f"Debt/Equity     : {fmt_num(info.get('debtToEquity'))}",
            f"",
            f"── Dividends ───────────────────────",
            f"Dividend Yield  : {pct('dividendYield')}",
            f"Payout Ratio    : {pct('payoutRatio')}",
            f"",
            f"── 52-Week Range ───────────────────",
            f"52W High        : ₹{fmt_num(info.get('fiftyTwoWeekHigh'))}",
            f"52W Low         : ₹{fmt_num(info.get('fiftyTwoWeekLow'))}",
            f"",
            f"── About ───────────────────────────",
        ]

        desc = info.get("longBusinessSummary", "")
        lines.append(desc[:400] + "..." if len(desc) > 400 else desc or "No description available.")

        return "\n".join(lines)

    except Exception as e:
        return f"Error fetching fundamentals for '{symbol}': {str(e)}"


# ── Tool 4: Nifty 50 / Index Price ────────────────────────────────────────────

@tool
def get_index_price(index: str = "NIFTY50") -> str:
    """
    Get the current level of a major Indian stock market index.

    Fetches the real-time index level, intraday change, and day high/low
    for the requested index. Useful for gauging overall market direction
    before analysing individual stocks.

    Args:
        index: Name of the Indian market index. Case-insensitive.
               Supported values:
               - 'NIFTY50' or 'NIFTY'     → NSE Nifty 50
               - 'SENSEX'  or 'BSE'        → BSE Sensex
               - 'BANKNIFTY'               → Nifty Bank Index
               - 'NIFTYIT'                 → Nifty IT Index
               - 'NIFTYMIDCAP'             → Nifty Midcap 50
               Default: 'NIFTY50'

    Returns:
        A formatted string with index level, change (points and %),
        previous close, and intraday high/low.
        Returns an error message string if the index is not recognised.

    Example:
        get_index_price("NIFTY50")
        get_index_price("SENSEX")
        get_index_price("BANKNIFTY")
    """
    INDEX_MAP = {
        "NIFTY50":      "^NSEI",
        "NIFTY":        "^NSEI",
        "SENSEX":       "^BSESN",
        "BSE":          "^BSESN",
        "BANKNIFTY":    "^NSEBANK",
        "NIFTYIT":      "^CNXIT",
        "NIFTYMIDCAP":  "^NSEMDCP50",
    }
    try:
        key        = index.upper().strip().replace(" ", "")
        ticker_sym = INDEX_MAP.get(key, f"^{key}")
        info       = yf.Ticker(ticker_sym).info
        price      = info.get("regularMarketPrice") or info.get("currentPrice")
        prev       = info.get("regularMarketPreviousClose") or info.get("previousClose")

        if not price:
            return f"Could not fetch index data for '{index}'."

        change     = round(price - prev, 2) if prev else 0
        change_pct = round((change / prev) * 100, 2) if prev else 0
        direction  = "▲" if change >= 0 else "▼"

        return (
            f"📊 {info.get('shortName', index)}\n"
            f"Level      : {fmt_num(price)}\n"
            f"Change     : {direction} {abs(change)} ({abs(change_pct)}%)\n"
            f"Prev Close : {fmt_num(prev)}\n"
            f"Day High   : {fmt_num(info.get('dayHigh'))}\n"
            f"Day Low    : {fmt_num(info.get('dayLow'))}\n"
        )
    except Exception as e:
        return f"Error fetching index '{index}': {str(e)}"


# ── Tool 5: SIP Return Calculator ─────────────────────────────────────────────

@tool
def calculate_sip_returns(
    monthly_amount: float,
    annual_return_pct: float,
    years: int
) -> str:
    """
    Calculate the estimated future corpus from a monthly SIP investment.

    Uses the standard SIP Future Value formula with monthly compounding
    to project how a fixed monthly investment grows over time at a given
    annual return rate. Useful for planning mutual fund SIPs or recurring
    equity investments.

    Formula:
        FV = P × [((1 + r)^n - 1) / r] × (1 + r)
        where r = monthly rate, n = total months, P = monthly amount

    Args:
        monthly_amount    : Fixed amount invested every month in INR.
                            Example: 5000.0 (for ₹5,000/month)
        annual_return_pct : Expected annual return as a percentage.
                            Example: 12.0 (for 12% p.a.)
                            Typical ranges: 6–8% (debt), 10–14% (equity)
        years             : Investment duration in full years.
                            Example: 10

    Returns:
        A formatted summary showing:
        - Monthly SIP amount and duration
        - Total capital invested
        - Estimated final corpus
        - Wealth gain (profit)
        - Absolute return percentage
        Always includes a disclaimer about market-linked variability.

    Example:
        calculate_sip_returns(5000, 12, 10)
        calculate_sip_returns(10000, 8, 15)
    """
    try:
        r = (annual_return_pct / 100) / 12   # monthly rate
        n = years * 12                        # total months

        if r == 0:
            fv = monthly_amount * n
        else:
            fv = monthly_amount * (((1 + r) ** n - 1) / r) * (1 + r)

        invested    = monthly_amount * n
        wealth_gain = fv - invested

        return (
            f"📊 SIP Calculator Results\n"
            f"{'─'*35}\n"
            f"Monthly SIP      : ₹{fmt_num(monthly_amount)}\n"
            f"Duration         : {years} years ({n} months)\n"
            f"Expected Return  : {annual_return_pct}% p.a.\n"
            f"{'─'*35}\n"
            f"Total Invested   : ₹{fmt_num(invested)}\n"
            f"Estimated Corpus : ₹{fmt_num(fv)}\n"
            f"Wealth Gain      : ₹{fmt_num(wealth_gain)}\n"
            f"Absolute Return  : {fmt_num((wealth_gain / invested) * 100)}%\n"
            f"{'─'*35}\n"
            f"⚠️  This is an estimate. Actual returns depend on market conditions."
        )
    except Exception as e:
        return f"SIP calculation error: {str(e)}"


# ── Tool 6: Mutual Fund NAV (MFapi.in) ────────────────────────────────────────

@tool
def get_mutual_fund_nav(scheme_code: str) -> str:
    """
    Get the latest NAV and recent NAV history for an Indian mutual fund scheme.

    Fetches fund metadata and the last 5 NAV (Net Asset Value) entries for
    the given AMFI scheme code using the free MFapi.in API. Use the
    search_mutual_fund tool first to find the correct scheme code.

    Args:
        scheme_code: Numeric AMFI scheme code as a string.
                     Examples: '120503' (HDFC Top 100), '119598' (SBI Bluechip)
                     Find codes via search_mutual_fund("fund name").

    Returns:
        A formatted report showing:
        - Fund name, fund house, category, and type
        - Latest NAV with date
        - Last 5 NAV values with dates (most recent first)
        Returns an error message string if the scheme code is invalid.

    Example:
        get_mutual_fund_nav("120503")
        get_mutual_fund_nav("119598")
    """
    try:
        url  = f"https://api.mfapi.in/mf/{scheme_code}"
        resp = requests.get(url, timeout=10)
        data = resp.json()

        meta     = data.get("meta", {})
        nav_data = data.get("data", [])

        if not nav_data:
            return f"No NAV data found for scheme code '{scheme_code}'."

        latest   = nav_data[0]
        recent_5 = nav_data[:5]

        lines = [
            f"💰 {meta.get('scheme_name', 'Unknown Fund')}",
            f"Fund House : {meta.get('fund_house', 'N/A')}",
            f"Category   : {meta.get('scheme_category', 'N/A')}",
            f"Type       : {meta.get('scheme_type', 'N/A')}",
            f"",
            f"Latest NAV : ₹{latest['nav']}  (as of {latest['date']})",
            f"",
            f"Recent NAV History:",
            f"{'Date':<14} {'NAV':>10}",
            f"{'─'*26}",
        ]
        for row in recent_5:
            lines.append(f"{row['date']:<14} ₹{row['nav']:>10}")

        return "\n".join(lines)

    except Exception as e:
        return f"Error fetching mutual fund NAV for scheme '{scheme_code}': {str(e)}"


@tool
def search_mutual_fund(query: str) -> str:
    """
    Search for Indian mutual fund schemes by name or keyword.

    Queries the MFapi.in database and returns the top 10 matching schemes
    along with their AMFI scheme codes. Use the returned scheme code with
    get_mutual_fund_nav to fetch NAV details and history.

    Args:
        query: Search keyword or partial fund name.
               Examples: 'HDFC Top 100', 'SBI Bluechip', 'Axis Small Cap',
               'Mirae Emerging', 'Parag Parikh Flexi'

    Returns:
        A list of up to 10 matching mutual fund schemes, each showing:
        - Scheme Code (use this with get_mutual_fund_nav)
        - Full Scheme Name
        Returns a not-found message if no schemes match the query.

    Example:
        search_mutual_fund("HDFC Top 100")
        search_mutual_fund("Axis Bluechip")
        search_mutual_fund("Parag Parikh")
    """
    try:
        url     = f"https://api.mfapi.in/mf/search?q={query.replace(' ', '%20')}"
        resp    = requests.get(url, timeout=10)
        results = resp.json()

        if not results:
            return f"No mutual funds found matching '{query}'."

        lines = [f"Mutual funds matching '{query}':\n"]
        for fund in results[:10]:   # top 10 matches
            lines.append(f"  Scheme Code : {fund.get('schemeCode')}")
            lines.append(f"  Name        : {fund.get('schemeName')}")
            lines.append("")

        lines.append("Use get_mutual_fund_nav with the Scheme Code to get NAV details.")
        return "\n".join(lines)

    except Exception as e:
        return f"Error searching mutual funds for '{query}': {str(e)}"


# ── Tool 7: Disclaimer ────────────────────────────────────────────────────────

@tool
def get_disclaimer() -> str:
    """
    Return the SEBI compliance disclaimer for FinBot.

    Always call this tool when the user asks for:
    - Direct buy or sell recommendations
    - Portfolio construction or rebalancing advice
    - Which stock or mutual fund to invest in
    - Any personalised investment guidance

    FinBot is NOT a SEBI-registered investment advisor. This disclaimer
    must be shown to keep the product legally compliant in India.

    Returns:
        A formatted disclaimer string covering:
        - SEBI registration status
        - Advice to consult a registered financial advisor
        - Market risk warning
        - Regulatory references (SEBI / NSE / BSE)
    """
    return (
        "⚠️  IMPORTANT DISCLAIMER\n"
        "─────────────────────────────────────────────────────\n"
        "FinBot is NOT a SEBI-registered investment advisor.\n"
        "All information provided is for educational and\n"
        "informational purposes only.\n\n"
        "• Do NOT make investment decisions based solely on\n"
        "  this chatbot's output.\n"
        "• Past performance does not guarantee future results.\n"
        "• Please consult a SEBI-registered financial advisor\n"
        "  before investing.\n"
        "• Stock market investments are subject to market risk.\n"
        "─────────────────────────────────────────────────────\n"
        "Regulated by: SEBI | NSE | BSE"
    )


# ── Export all tools ──────────────────────────────────────────────────────────

ALL_TOOLS = [
    get_stock_price,
    get_historical_data,
    get_fundamentals,
    get_index_price,
    calculate_sip_returns,
    get_mutual_fund_nav,
    search_mutual_fund,
    get_disclaimer,
]
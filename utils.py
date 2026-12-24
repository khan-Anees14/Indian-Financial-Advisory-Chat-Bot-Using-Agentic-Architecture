import yfinance as yf
from functools import lru_cache

SPECIAL_SYMBOLS = {
    "SBI": "SBIN.NS",
    "SBIN": "SBIN.NS",
    "NIFTY": "^NSEI",
    "BANKNIFTY": "^NSEBANK"
}

def normalise_symbol(symbol: str) -> str:
    symbol = symbol.upper().strip()
    if symbol in SPECIAL_SYMBOLS:
        return SPECIAL_SYMBOLS[symbol]
    if "." not in symbol:
        return f"{symbol}.NS"
    return symbol

@lru_cache(maxsize=100)
def get_info(sym: str):
    return yf.Ticker(sym).info

def fmt(val):
    try:
        return f"{float(val):,.2f}"
    except:
        return "N/A"


def fmt_num(val, decimals: int = 2) -> str:
    if val is None:
        return "N/A"
    try:
        return f"{float(val):,.{decimals}f}"
    except Exception:
        return str(val)
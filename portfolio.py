import yfinance as yf
from utils import normalise_symbol
from db import portfolio_col


# Add stock
def add_stock(user_id: str, symbol: str, qty: int, buy_price: float):
    portfolio_col.insert_one({
        "user_id": user_id,
        "symbol": symbol,
        "qty": qty,
        "buy_price": buy_price
    })


# Get portfolio from MongoDB
def get_portfolio(user_id: str):
    return list(portfolio_col.find({"user_id": user_id}, {"_id": 0}))


# Calculate portfolio value
def calculate_portfolio_value(user_id: str):
    portfolio = get_portfolio(user_id)

    total_value = 0
    total_invested = 0
    result = []

    for stock in portfolio:
        sym = normalise_symbol(stock["symbol"])
        price = yf.Ticker(sym).info.get("currentPrice", 0)

        value = price * stock["qty"]
        invested = stock["qty"] * stock["buy_price"]
        pnl = value - invested

        total_value += value
        total_invested += invested

        result.append({
            "symbol": sym,
            "price": price,
            "value": value,
            "pnl": pnl
        })

    # ALWAYS return stocks key (even if empty)
    return {
        "stocks": result,
        "total_value": total_value,
        "total_invested": total_invested,
        "pnl": total_value - total_invested
    }
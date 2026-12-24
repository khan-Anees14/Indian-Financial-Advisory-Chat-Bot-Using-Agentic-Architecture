from pydantic import BaseModel
from typing import Optional, Literal

# ---------------- Requests -----------------------------------------------
class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default-thread"   # allows multi-user session


class IngestCSVRequest(BaseModel):
    csv_path: str
    text_columns: Optional[list[str]] = None
  

# ---------------- Responses -----------------------------------------------
class ChatResponse(BaseModel):
    reply: str
    thread_id: str

class StockPriceResponse(BaseModel):
    symbol: str
    name: str
    current_price: float
    change: float
    change_pct: float
    volume: int
    market_cap: Optional[float]
    currency: str

class OHLCPoint(BaseModel):
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int

class HistoricalDataResponse(BaseModel):
    symbol: str
    period: str
    data: list[OHLCPoint]

 
class FundamentalsResponse(BaseModel):
    symbol: str
    name: str
    sector: str
    industry: str
    pe_ratio: Optional[float]
    eps: Optional[float]
    dividend_yield: Optional[float]
    market_cap: Optional[float]
    week_52_high: Optional[float]
    week_52_low: Optional[float]
    description: Optional[str]
 
 
class MutualFundResponse(BaseModel):
    scheme_code: str
    scheme_name: str
    nav: float
    date: str
 
 
class HealthResponse(BaseModel):
    status: str
    llm_model: str
    message: str



class LoginRequest(BaseModel):
    username: str
    password: str

class PortfolioRequest(BaseModel):
    user_id: str
    symbol: str
    qty: int
    buy_price: float


class RiskRequest(BaseModel):
    age: int
    income: float
    goal: str
    risk_appetite: str



# after chatgpt cosultation
from pydantic import BaseModel

class StockInput(BaseModel):
    symbol: str

class HistoricalInput(BaseModel):
    symbol: str
    period: str = "1m"

class SIPInput(BaseModel):
    monthly_amount: float
    annual_return_pct: float
    years: int

class MFInput(BaseModel):
    scheme_code: str

class MFSearchInput(BaseModel):
    query: str
    
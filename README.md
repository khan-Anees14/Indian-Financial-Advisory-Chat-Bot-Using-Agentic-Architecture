# Indian-Financial-Advisory-Chat-Bot-Using-Agentic-Architecture
It is a Chat-Bot that provides the complete exposure of the Stock Market including price, high and low, candle effect by year, month, and week wise, it also has several features like SIP calculator, investment management with detailed graph, Portfolio manager etc.




**Indian Stock Market AI Chatbot**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2-1C3C3C?style=flat-square)](https://langchain-ai.github.io/langgraph)
[![Groq](https://img.shields.io/badge/Groq-LLaMA_3.1-F55036?style=flat-square)](https://groq.com)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)

*Agentic RAG chatbot for Indian financial markets — real-time NSE/BSE data, FinBERT sentiment, SIP calculator, portfolio tracker. 100% free APIs.*

</div>

---

## 📸 Features

| | Feature | Description |
|---|---|---|
| 🤖 | **AI Chat (Streaming)** | Token-by-token streaming responses via Groq + LLaMA 3.1 |
| 📈 | **Candlestick Charts** | Plotly OHLC charts with volume + 20-day MA for any NSE/BSE stock |
| 🧠 | **FinBERT Sentiment** | News sentiment analysis using ProsusAI/finbert on live Yahoo Finance news |
| 🧮 | **SIP Calculator** | Visual SIP return projections with corpus growth chart |
| 💼 | **Portfolio Tracker** | Real-time P&L tracking with allocation pie chart |
| 🔗 | **Agentic RAG** | LangGraph agent that calls tools autonomously to answer financial queries |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Streamlit Frontend                    │
│  ┌──────────────┐  ┌──────────────────────────────────┐ │
│  │  Sidebar     │  │         Main Dashboard           │ │
│  │  AI Chat     │  │  📈 Charts │ 🧠 Sentiment        │ │
│  │  (Streaming) │  │  🧮 SIP    │ 💼 Portfolio        │ │
│  └──────┬───────┘  └──────────────────────────────────┘ │
└─────────┼───────────────────────────────────────────────┘
          │ SSE Stream / REST
┌─────────▼───────────────────────────────────────────────┐
│                    FastAPI Backend                       │
│  POST /chat/stream    GET /stock/price/{symbol}         │
│  POST /chat           GET /stock/history/{symbol}       │
│  GET  /sentiment/{s}  GET /stock/fundamentals/{symbol}  │
│  GET  /mf/search      GET /mf/nav/{code}                │
│  GET  /sip/calculate  GET /index/{name}                 │
└─────────┬───────────────────────────────────────────────┘
          │
┌─────────▼───────────────────────────────────────────────┐
│               LangGraph Agentic Loop                    │
│                                                         │
│   HumanMessage ──► Agent Node ──► Tool Node ──┐        │
│                        ▲                      │        │
│                        └──────────────────────┘        │
│                        (loops until final answer)       │
└─────────┬───────────────────────────────────────────────┘
          │
┌─────────▼───────────────────────────────────────────────┐
│                      Tools                              │
│                                                         │
│  yfinance (NSE/BSE)     MFapi.in (Mutual Funds)        │
│  ┌─────────────────┐    ┌──────────────────────┐       │
│  │ get_stock_price │    │ search_mutual_fund   │       │
│  │ get_historical  │    │ get_mutual_fund_nav  │       │
│  │ get_fundamentals│    └──────────────────────┘       │
│  │ get_index_price │                                   │
│  │ calculate_sip   │    ProsusAI/FinBERT               │
│  │ get_disclaimer  │    ┌──────────────────────┐       │
│  └─────────────────┘    │ News Sentiment       │       │
│                         └──────────────────────┘       │
└─────────────────────────────────────────────────────────┘
          │
┌─────────▼───────────────────────────────────────────────┐
│                  LLM: Groq API                          │
│         llama-3.1-8b-instant  (free tier)               │
│         Native tool calling · ~1s response              │
└─────────────────────────────────────────────────────────┘
```


---

## ⚡ Quick Start

### 1. Clone & install dependencies

```bash
git clone https://github.com/yourname/finbot.git
cd finbot
pip install -r requirements.txt
```

### 2. Get a free Groq API key

1. Go to **[console.groq.com](https://console.groq.com)**
2. Sign up (free) → Create API Key
3. Copy the key (starts with `gsk_...`)

### 3. Set the API key

```bash
# Option A — environment variable (recommended)
export GROQ_API_KEY=gsk_your_key_here

# Option B — paste directly in agent.py line 18
api_key="gsk_your_key_here"
```

### 4. Run the backend

```bash
uvicorn main:app --reload --port 8000
```

### 5. Run the frontend

```bash
streamlit run streamlit_app.py
```

### 6. Open in browser

```
http://localhost:8501
```

> **API Docs (Swagger UI):** http://localhost:8000/docs

---

## 🔌 API Endpoints

### Chat
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/chat` | Standard chat (full response) |
| `POST` | `/chat/stream` | **Streaming chat via SSE** — tokens delivered live |

```bash
# Streaming example
curl -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "What is the price of TCS?", "thread_id": "user-1"}'
```

### Stocks (NSE/BSE via yfinance — free)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/stock/price/{symbol}` | Live price, change %, volume, market cap |
| `GET` | `/stock/history/{symbol}?period=6mo` | OHLC data for charts |
| `GET` | `/stock/fundamentals/{symbol}` | P/E, EPS, ROE, dividends, sector |

**Symbol format:** `TCS`, `RELIANCE`, `HDFCBANK` — `.NS` (NSE) appended automatically. Use `.BO` for BSE.

**Period options:** `1d` `5d` `1mo` `3mo` `6mo` `1y` `2y` `5y` `ytd` `max`

### Indices
| Query | Symbol |
|---|---|
| Nifty 50 | `NIFTY50` |
| Sensex | `SENSEX` |
| Bank Nifty | `BANKNIFTY` |
| Nifty IT | `NIFTYIT` |

### Mutual Funds (MFapi.in — free, no key)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/mf/search?q=SBI Bluechip` | Search funds, get scheme codes |
| `GET` | `/mf/nav/{scheme_code}` | NAV history by AMFI scheme code |

### Sentiment (FinBERT)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/sentiment/{symbol}?max_news=10` | FinBERT sentiment on latest news |

### SIP Calculator
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/sip/calculate?monthly_amount=5000&annual_return_pct=12&years=10` | SIP projection |

---

## 💬 Example Chat Queries

```
"What is the current price of TCS?"
"Show me 1 year chart of Reliance"
"What are the fundamentals of HDFC Bank?"
"What is the Nifty 50 level today?"
"Calculate SIP of ₹5000/month for 10 years at 12%"
"Search for Axis Midcap mutual fund"
"Compare TCS and Infosys"
"What is the market cap of Airtel?"
"Should I invest in SBI?" → triggers SEBI disclaimer
```

---

## 🗺️ Top 10 NSE Symbols

| # | Company | Symbol |
|---|---|---|
| 1 | Reliance Industries | `RELIANCE` |
| 2 | Tata Consultancy Services | `TCS` |
| 3 | HDFC Bank | `HDFCBANK` |
| 4 | Bharti Airtel | `BHARTIARTL` |
| 5 | ICICI Bank | `ICICIBANK` |
| 6 | State Bank of India | `SBIN` |
| 7 | Infosys | `INFY` |
| 8 | Hindustan Unilever | `HINDUNILVR` |
| 9 | ITC Limited | `ITC` |
| 10 | Larsen & Toubro | `LT` |

---

## 🔧 Configuration

### Switch LLM model (agent.py line 18)

```python
# Fast (default) — best for most queries
model="llama-3.1-8b-instant"

# Smarter — better reasoning, slightly slower
model="llama-3.3-70b-versatile"
```

### FinBERT Sentiment
First run downloads the `ProsusAI/finbert` model (~500 MB) from HuggingFace and caches it locally. Subsequent runs are instant.

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `fastapi` + `uvicorn` | REST + SSE backend |
| `langgraph` + `langchain` | Agentic loop, tool orchestration |
| `langchain-groq` | Groq LLM integration |
| `streamlit` | Dashboard frontend |
| `plotly` | Candlestick + area charts |
| `yfinance` | NSE/BSE stock data (free) |
| `requests` | MFapi.in mutual fund data (free) |
| `transformers` + `torch` | FinBERT sentiment model |
| `pandas` | Data processing |

---

## ⚠️ Legal Disclaimer

> FinBot is **NOT** a SEBI-registered investment advisor.
> All information provided is for **educational and informational purposes only**.
> Do **not** make investment decisions based solely on this chatbot.
> Stock market investments are subject to market risk.
> Please consult a SEBI-registered financial advisor before investing.
>
> Regulated by: **SEBI** | **NSE** | **BSE**

---

## 🚀 Roadmap

- [ ] Streamlit Cloud / Railway deployment
- [ ] Multi-user auth (FastAPI + JWT)
- [ ] FinBERT Twitter/X sentiment
- [ ] Portfolio rebalancing suggestions (MPT / Sharpe Ratio)
- [ ] Reinforcement learning portfolio strategy
- [ ] WhatsApp / Telegram bot integration
- [ ] Historical backtesting tool

---

<div align="center">

Built with ❤️ using LangGraph · Groq · Streamlit · yfinance

</div>

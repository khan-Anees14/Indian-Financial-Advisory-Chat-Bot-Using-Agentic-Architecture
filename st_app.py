import time
import requests
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
from plotly.subplots import make_subplots

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FinBot",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ── Theme / CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Syne:wght@400;600;700;800&display=swap');

/* ── Root ── */
            
:root {
    --bg:         #0d0f14;
    --surface:    #13161e;
    --surface2:   #1a1e2a;
    --border:     #252a38;
    --accent:     #00e5a0;
    --accent2:    #3d6fff;
    --red:        #ff4d6d;
    --text:       #e8eaf0;
    --muted:      #6b7280;
    --mono:       'DM Mono', monospace;
    --head:       'Syne', sans-serif;
}

html, body, [data-testid="stAppViewContainer"] {
    background: var(--bg) !important;
    color: var(--text) !important;
    font-family: var(--mono) !important;
}

/* hide default streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
[data-testid="stDecoration"] { display: none; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] * { color: var(--text) !important; }

/* ── Top bar brand ── */
.finbot-brand {
    font-family: var(--head);
    font-size: 1.5rem;
    font-weight: 800;
    color: var(--accent);
    letter-spacing: -0.5px;
    padding: 0 0 1rem 0;
    border-bottom: 1px solid var(--border);
    margin-bottom: 1rem;
}
.finbot-brand span { color: var(--text); }

/* ── Chat bubbles ── */
.chat-wrap { display: flex; flex-direction: column; gap: 0.6rem; }

.bubble-user {
    align-self: flex-end;
    background: var(--accent2);
    color: #fff !important;
    padding: 0.6rem 1rem;
    border-radius: 16px 16px 4px 16px;
    max-width: 85%;
    font-size: 0.82rem;
    line-height: 1.5;
}
.bubble-bot {
    align-self: flex-start;
    background: var(--surface2);
    border: 1px solid var(--border);
    color: var(--text) !important;
    padding: 0.6rem 1rem;
    border-radius: 4px 16px 16px 16px;
    max-width: 90%;
    font-size: 0.82rem;
    line-height: 1.6;
    white-space: pre-wrap;
}
.bubble-bot strong { color: var(--accent); }

/* ── Cards ── */
.metric-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1rem 1.2rem;
    text-align: center;
}
.metric-label {
    font-family: var(--head);
    font-size: 0.68rem;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 0.3rem;
}
.metric-value {
    font-family: var(--head);
    font-size: 1.6rem;
    font-weight: 700;
    color: var(--text);
}
.metric-delta-pos { color: var(--accent);  font-size: 0.8rem; }
.metric-delta-neg { color: var(--red);     font-size: 0.8rem; }

/* ── Section header ── */
.section-title {
    font-family: var(--head);
    font-size: 1rem;
    font-weight: 700;
    letter-spacing: 0.5px;
    color: var(--accent);
    margin: 1.2rem 0 0.6rem;
    text-transform: uppercase;
}

/* ── Sentiment bar ── */
.sent-bar-wrap { display: flex; height: 12px; border-radius: 6px; overflow: hidden; margin: 0.5rem 0; }
.sent-pos { background: #00e5a0; }
.sent-neu { background: #6b7280; }
.sent-neg { background: #ff4d6d; }

/* ── News pill ── */
.news-pill {
    display: inline-block;
    font-size: 0.65rem;
    padding: 2px 8px;
    border-radius: 20px;
    font-family: var(--head);
    font-weight: 600;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}
.pill-positive { background: rgba(0,229,160,0.15); color: #00e5a0; border: 1px solid #00e5a020; }
.pill-negative { background: rgba(255,77,109,0.15); color: #ff4d6d; border: 1px solid #ff4d6d20; }
.pill-neutral  { background: rgba(107,114,128,0.2); color: #9ca3af; border: 1px solid #6b728040; }

/* ── Portfolio table ── */
.pf-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
.pf-table th {
    font-family: var(--head);
    font-size: 0.65rem;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: var(--muted);
    padding: 0.5rem 0.8rem;
    border-bottom: 1px solid var(--border);
    text-align: right;
}
.pf-table th:first-child { text-align: left; }
.pf-table td {
    padding: 0.6rem 0.8rem;
    border-bottom: 1px solid var(--border)50;
    text-align: right;
    color: var(--text);
}
.pf-table td:first-child { text-align: left; font-weight: 500; }
.pf-table tr:hover td { background: var(--surface2); }
.pos { color: #00e5a0; }
.neg { color: #ff4d6d; }

/* ── Inputs ── */
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stSelectbox"] select {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
    border-radius: 8px !important;
    font-family: var(--mono) !important;
}

/* ── All buttons — default style ── */
[data-testid="stButton"] button,
[data-testid="stFormSubmitButton"] button {
    background: var(--surface2) !important;
    color: var(--text) !important;
    font-family: var(--head) !important;
    font-weight: 600 !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    transition: background 0.15s ease, border-color 0.15s ease !important;
}
[data-testid="stButton"] button:hover,
[data-testid="stFormSubmitButton"] button:hover {
    background: var(--surface) !important;
    border-color: var(--accent) !important;
    color: var(--accent) !important;
}

/* ── Send button — always bright green, always visible ── */
[data-testid="stFormSubmitButton"] button {
    background: var(--accent) !important;
    color: #000 !important;
    border: none !important;
    font-weight: 700 !important;
}
[data-testid="stFormSubmitButton"] button:hover {
    background: #00c988 !important;
    color: #000 !important;
    border: none !important;
}
[data-testid="stFormSubmitButton"] button:active {
    background: #00b077 !important;
    color: #000 !important;
    transform: scale(0.98) !important;
}

/* ── Tabs ── */
[data-testid="stTabs"] [role="tab"] {
    font-family: var(--head) !important;
    font-size: 0.8rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.5px !important;
    color: var(--muted) !important;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
    color: var(--accent) !important;
    border-bottom: 2px solid var(--accent) !important;
}

/* ── Slider ── */
[data-testid="stSlider"] { accent-color: var(--accent); }

/* ── Disclaimer ── */
.disclaimer {
    font-size: 0.7rem;
    color: var(--muted);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 0.6rem 0.8rem;
    margin-top: 1rem;
    line-height: 1.6;
}
</style>
""", unsafe_allow_html=True)

# ── Config ────────────────────────────────────────────────────────────────────
API_BASE    = "http://localhost:8000"
THREAD_ID   = "finbot-streamlit-session"

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="DM Mono, monospace", color="#e8eaf0", size=11),
    xaxis=dict(gridcolor="#252a38", showgrid=True, zeroline=False),
    yaxis=dict(gridcolor="#252a38", showgrid=True, zeroline=False),
    margin=dict(l=10, r=10, t=30, b=10),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="#252a38"),
)

# ── Session State ─────────────────────────────────────────────────────────────
defaults = {
    "chat_history":  [],
    "portfolio":     [],
    "chart_symbol":  "TCS",
    "chart_period":  "6mo",
    "chart_price":   None,
    "chart_hist":    None,
    "chart_fund":    None,
    "sent_symbol":   "",
    "sent_result":   None,
    "sip_result":    None,
    "sip_inputs":    (5000, 12, 10),
    "pf_data":       {},
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Helpers ───────────────────────────────────────────────────────────────────

def api_get(path: str, params: dict = None):
    try:
        r = requests.get(f"{API_BASE}{path}", params=params, timeout=121)
        r.raise_for_status()
        return r.json(), None
    except Exception as e:
        return None, str(e)


def api_post(path: str, payload: dict):
    try:
        r = requests.post(f"{API_BASE}{path}", json=payload, timeout=121)
        r.raise_for_status()
        return r.json(), None
    except Exception as e:
        return None, str(e)


def price_color(val: float) -> str:
    return "pos" if val >= 0 else "neg"


def fmt_inr(val: float, crore: bool = False) -> str:
    if val is None:
        return "—"
    if crore:
        return f"₹{val/1e7:,.0f} Cr"
    return f"₹{val:,.2f}"


# ── SIDEBAR: Chat (isolated fragment — does NOT rerun main page) ──────────────
with st.sidebar:
    st.markdown('<div class="finbot-brand">Fin<span>Bot</span> 🤖</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">AI Chat</div>', unsafe_allow_html=True)

    @st.fragment
    def chat_panel():
        # ── Message history ──
        chat_container = st.container(height=460)
        with chat_container:
            if not st.session_state.chat_history:
                st.markdown(
                    '<div class="bubble-bot">👋 Hi! Ask me about any Indian stock, '
                    'mutual fund, index, or SIP plan.</div>',
                    unsafe_allow_html=True,
                )
            for msg in st.session_state.chat_history:
                role_class = "bubble-user" if msg["role"] == "user" else "bubble-bot"
                st.markdown(
                    f'<div class="{role_class}">{msg["content"]}</div>',
                    unsafe_allow_html=True,
                )

        # ── Input form ──
        with st.form("chat_form", clear_on_submit=True):
            user_msg = st.text_input(
                "Message", placeholder="e.g. Price of INFY, Nifty 50 level...",
                label_visibility="collapsed"
            )
            send = st.form_submit_button("Send ↗", use_container_width=True)

        if send and user_msg.strip():
            # Add user message immediately
            st.session_state.chat_history.append({"role": "user", "content": user_msg})
            st.rerun(scope="fragment")

        # ── Streaming: if last message is from user, fetch bot reply ──
        if (st.session_state.chat_history and
                st.session_state.chat_history[-1]["role"] == "user"):

            user_q = st.session_state.chat_history[-1]["content"]
            reply_tokens = []

            # Show a live typewriter bubble while streaming
            with chat_container:
                placeholder = st.empty()

            try:
                with requests.Session() as session:
                    with session.post(
                        f"{API_BASE}/chat/stream",
                        json={"message": user_q, "thread_id": THREAD_ID},
                        stream=True,
                        timeout=121,
                    ) as resp:
                        resp.raise_for_status()
                        for raw_line in resp.iter_lines():
                            if not raw_line:
                                continue
                            line = raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line
                            if not line.startswith("data:"):
                                continue
                            token = line[5:].strip()
                            if token == "[DONE]":
                                break
                            if token.startswith("[ERROR]"):
                                reply_tokens.append(token)
                                break
                            # Restore escaped newlines
                            token = token.replace("\\n", "\n")
                            reply_tokens.append(token)
                            # Update placeholder with accumulated text so far
                            partial = "".join(reply_tokens)
                            placeholder.markdown(
                                f'<div class="bubble-bot">{partial}▌</div>',
                                unsafe_allow_html=True,
                            )
            except Exception as e:
                reply_tokens = [f"Error: {e}"]

            # Finalise — remove cursor, save to history
            final_reply = "".join(reply_tokens)
            placeholder.empty()
            st.session_state.chat_history.append({"role": "bot", "content": final_reply})
            st.rerun(scope="fragment")

        # ── Clear button ──
        if st.button("Clear chat", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun(scope="fragment")

        st.markdown(
            '<div class="disclaimer">⚠️ Not SEBI-registered advice. '
            'For educational purposes only.</div>',
            unsafe_allow_html=True,
        )

    chat_panel()

# ── MAIN AREA: Tabs ───────────────────────────────────────────────────────────
tab_chart, tab_sentiment, tab_sip, tab_portfolio, tab_mf = st.tabs([
    "📈  Charts & Price",
    "🧠  Sentiment",
    "🧮  SIP Calculator",
    "💼  Portfolio",
    "💰  Mutual Funds",
])

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 – Charts & Price
# ═══════════════════════════════════════════════════════════════════════════════
with tab_chart:
    st.markdown('<div class="section-title">Stock / Index Lookup</div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns([2, 1.5, 1])
    with c1:
        symbol_input = st.text_input(
            "Symbol", value="TCS",
            placeholder="TCS, RELIANCE, HDFCBANK...",
            label_visibility="visible"
        )
    with c2:
        period_map = {
            "1 Day": "1d", "1 Week": "5d", "1 Month": "1mo",
            "3 Months": "3mo", "6 Months": "6mo",
            "1 Year": "1y", "5 Years": "5y",
        }
        period_label = st.selectbox("Period", list(period_map.keys()), index=4)
        period = period_map[period_label]
    with c3:
        st.markdown("<br>", unsafe_allow_html=True)
        fetch_btn = st.button("Fetch Data", use_container_width=True)

    if fetch_btn:
        sym_new = symbol_input.upper().strip()
        per_new = period
        st.session_state.chart_symbol = sym_new
        st.session_state.chart_period = per_new
        # Fetch and cache both price and history
        with st.spinner("Loading price data..."):
            st.session_state.chart_price, _ = api_get(f"/stock/price/{sym_new}")
        with st.spinner("Loading chart data..."):
            st.session_state.chart_hist, _  = api_get(f"/stock/history/{sym_new}", params={"period": per_new})
        st.session_state.chart_fund = None   # reset fundamentals cache

    sym    = st.session_state.chart_symbol
    period = st.session_state.chart_period
    price_data = st.session_state.chart_price
    perr       = None

    if price_data:
        m1, m2, m3, m4, m5 = st.columns(5)
        delta_cls = "metric-delta-pos" if price_data["change"] >= 0 else "metric-delta-neg"
        arrow     = "▲" if price_data["change"] >= 0 else "▼"

        for col, label, value in [
            (m1, "Current Price",  fmt_inr(price_data["current_price"])),
            (m2, "Change",         f'{arrow} {abs(price_data["change"]):.2f} ({abs(price_data["change_pct"]):.2f}%)'),
            (m3, "Volume",         f'{price_data["volume"]:,}'),
            (m4, "Market Cap",     fmt_inr(price_data.get("market_cap"), crore=True)),
            (m5, "Name",           price_data.get("name", sym)),
        ]:
            with col:
                is_delta = label == "Change"
                dclass   = delta_cls if is_delta else "metric-value"
                st.markdown(
                    f'<div class="metric-card">'
                    f'<div class="metric-label">{label}</div>'
                    f'<div class="{dclass}" style="font-size:{"1rem" if is_delta else "1.1rem"};font-weight:700">{value}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
        st.markdown("")
    elif perr:
        st.error(f"Price fetch failed: {perr}")

    # Candlestick + Volume chart — uses cached data from Fetch button
    hist_data = st.session_state.chart_hist
    herr      = None

    if hist_data and hist_data.get("data"):
        df = pd.DataFrame(hist_data["data"])
        df["date"] = pd.to_datetime(df["date"])
        df["color"] = df.apply(lambda r: "#00e5a0" if r["close"] >= r["open"] else "#ff4d6d", axis=1)

        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.04,
            row_heights=[0.75, 0.25],
        )

        # Candlestick
        fig.add_trace(
            go.Candlestick(
                x=df["date"],
                open=df["open"], high=df["high"],
                low=df["low"],   close=df["close"],
                name=sym,
                increasing_line_color="#00e5a0",
                decreasing_line_color="#ff4d6d",
                increasing_fillcolor="rgba(0,229,160,0.15)",
                decreasing_fillcolor="rgba(255,77,109,0.15)",
            ),
            row=1, col=1,
        )

        # 20-period moving average
        if len(df) >= 20:
            df["ma20"] = df["close"].rolling(20).mean()
            fig.add_trace(
                go.Scatter(
                    x=df["date"], y=df["ma20"],
                    name="MA20", line=dict(color="#3d6fff", width=1.5, dash="dot"),
                ),
                row=1, col=1,
            )

        # Volume bars
        fig.add_trace(
            go.Bar(
                x=df["date"], y=df["volume"],
                name="Volume",
                marker_color=df["color"],
                opacity=0.7,
            ),
            row=2, col=1,
        )

        fig.update_layout(
            **PLOTLY_LAYOUT,
            height=520,
            title=dict(
                text=f"{sym}  ·  {period_label}",
                font=dict(family="Syne, sans-serif", size=14, color="#e8eaf0"),
                x=0.01,
            ),
            xaxis_rangeslider_visible=False,
            showlegend=True,
        )
        fig.update_yaxes(title_text="Price (₹)", row=1, col=1)
        fig.update_yaxes(title_text="Volume",     row=2, col=1)

        st.plotly_chart(fig, use_container_width=True)

    elif herr:
        st.error(f"Chart fetch failed: {herr}")

    # Fundamentals expander — fetch once on open, cache per symbol
    with st.expander("📊 Company Fundamentals"):
        if st.session_state.chart_fund is None:
            fund_data, _ = api_get(f"/stock/fundamentals/{sym}")
            st.session_state.chart_fund = fund_data
        fund_data = st.session_state.chart_fund
        if fund_data:
            f1, f2, f3 = st.columns(3)
            with f1:
                st.markdown("**Valuation**")
                st.write(f"P/E Ratio: {fund_data.get('pe_ratio') or '—'}")
                st.write(f"EPS:       ₹{fund_data.get('eps') or '—'}")
            with f2:
                st.markdown("**Sector**")
                st.write(fund_data.get("sector") or "—")
                st.write(fund_data.get("industry") or "—")
            with f3:
                st.markdown("**52-Week Range**")
                st.write(f"High: ₹{fund_data.get('week_52_high') or '—'}")
                st.write(f"Low:  ₹{fund_data.get('week_52_low') or '—'}")
            if fund_data.get("description"):
                st.markdown("---")
                st.caption(fund_data["description"][:400] + "...")
        else:
            st.info("No fundamentals data available for this symbol.")


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 – FinBERT Sentiment
# ═══════════════════════════════════════════════════════════════════════════════
with tab_sentiment:
    st.markdown('<div class="section-title">News Sentiment (FinBERT)</div>', unsafe_allow_html=True)
    st.caption("Runs ProsusAI/finbert locally — first load downloads ~500 MB model.")

    sc1, sc2 = st.columns([3, 1])
    with sc1:
        sent_sym = st.text_input("Stock Symbol", value="INFY", key="sent_sym",
                                 placeholder="INFY, TCS, RELIANCE...")
    with sc2:
        st.markdown("<br>", unsafe_allow_html=True)
        analyse_btn = st.button("Analyse Sentiment", use_container_width=True)

    # Only fetch on button click, then cache
    if analyse_btn and sent_sym.strip():
        with st.spinner("Fetching news and running FinBERT..."):
            result, serr = api_get(f"/sentiment/{sent_sym.strip()}")
        if serr:
            st.session_state.sent_result = {"_error": serr}
        else:
            st.session_state.sent_result = result
        st.session_state.sent_symbol = sent_sym.strip()

    sent_data = st.session_state.sent_result

    # Nothing fetched yet
    if sent_data is None:
        st.info("Enter a stock symbol and click **Analyse Sentiment** to start.")

    # Error state
    elif sent_data.get("_error"):
        st.error(f"Error: {sent_data['_error']}")

    elif sent_data.get("error"):
        st.warning(sent_data["error"])

    # Success
    elif sent_data.get("aggregate"):
        agg    = sent_data["aggregate"]
        scores = agg["avg_scores"]
        label  = agg["label"]
        emoji  = agg["emoji"]
        counts = agg["label_counts"]
        total  = sent_data["total_news"]

        ov1, ov2, ov3, ov4 = st.columns(4)
        for col, lbl, val in [
            (ov1, "Overall Sentiment", f'{emoji} {label.capitalize()}'),
            (ov2, "🟢 Positive",       f'{counts.get("positive", 0)} / {total}'),
            (ov3, "⚪ Neutral",        f'{counts.get("neutral", 0)} / {total}'),
            (ov4, "🔴 Negative",       f'{counts.get("negative", 0)} / {total}'),
        ]:
            with col:
                st.markdown(
                    f'<div class="metric-card">'
                    f'<div class="metric-label">{lbl}</div>'
                    f'<div class="metric-value" style="font-size:1.1rem">{val}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        # Sentiment distribution bar
        pos_pct = round(scores.get("positive", 0) * 100)
        neu_pct = round(scores.get("neutral",  0) * 100)
        neg_pct = 100 - pos_pct - neu_pct
        st.markdown(
            f'<div style="margin:1rem 0 0.3rem"><b>Sentiment Distribution</b></div>'
            f'<div class="sent-bar-wrap">'
            f'<div class="sent-pos" style="width:{pos_pct}%"></div>'
            f'<div class="sent-neu" style="width:{neu_pct}%"></div>'
            f'<div class="sent-neg" style="width:{neg_pct}%"></div>'
            f'</div>'
            f'<div style="display:flex;gap:1.5rem;font-size:0.72rem;color:#6b7280">'
            f'<span>🟢 Positive {pos_pct}%</span>'
            f'<span>⚪ Neutral {neu_pct}%</span>'
            f'<span>🔴 Negative {neg_pct}%</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Donut chart
        fig_sent = go.Figure(go.Pie(
            labels=["Positive", "Neutral", "Negative"],
            values=[scores["positive"], scores["neutral"], scores["negative"]],
            hole=0.65,
            marker_colors=["#00e5a0", "#6b7280", "#ff4d6d"],
            textinfo="label+percent",
            textfont=dict(family="DM Mono", size=11),
        ))
        fig_sent.update_layout(
            **PLOTLY_LAYOUT,
            height=280,
            showlegend=False,
            annotations=[dict(
                text=f"{emoji}<br>{label.upper()}",
                x=0.5, y=0.5, font_size=13,
                font_family="Syne, sans-serif",
                font_color="#e8eaf0",
                showarrow=False,
            )],
        )
        st.plotly_chart(fig_sent, use_container_width=True)

        # Per-article list
        st.markdown('<div class="section-title">News Articles</div>', unsafe_allow_html=True)
        for article in sent_data["articles"]:
            pill_cls = f"pill-{article['label']}"
            st.markdown(
                f'<div style="padding:0.7rem 0;border-bottom:1px solid #252a38">'
                f'<span class="news-pill {pill_cls}">{article["emoji"]} {article["label"]}</span>'
                f' <span style="font-size:0.65rem;color:#6b7280;margin-left:0.5rem">'
                f'{article["publisher"]}</span><br>'
                f'<a href="{article["link"]}" target="_blank" '
                f'style="color:#e8eaf0;text-decoration:none;font-size:0.82rem">'
                f'{article["title"]}</a>'
                f'</div>',
                unsafe_allow_html=True,
            )

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3 – SIP Calculator
# ═══════════════════════════════════════════════════════════════════════════════
with tab_sip:
    st.markdown('<div class="section-title">SIP Return Calculator</div>', unsafe_allow_html=True)

    sip1, sip2 = st.columns([1.2, 1.8])

    with sip1:
        monthly_amt  = st.number_input("Monthly SIP (₹)", min_value=100, max_value=10_000_000,
                                        value=5_000, step=500)
        expected_ret = st.slider("Expected Annual Return (%)", min_value=4, max_value=30,
                                  value=12, step=1)
        duration_yrs = st.slider("Duration (Years)", min_value=1, max_value=40,
                                  value=10, step=1)
        calc_btn = st.button("Calculate", use_container_width=True, key="sip_calc")

    if calc_btn:
        sip_result, _ = api_get("/sip/calculate", params={
            "monthly_amount":    monthly_amt,
            "annual_return_pct": expected_ret,
            "years":             duration_yrs,
        })
        if sip_result:
            st.session_state.sip_result = sip_result
            st.session_state.sip_inputs = (monthly_amt, expected_ret, duration_yrs)

    with sip2:
        sip_result = st.session_state.sip_result
        if sip_result is None:
            st.info("Set your SIP parameters and click **Calculate** to see projections.")
        elif sip_result:
            monthly_amt, expected_ret, duration_yrs = st.session_state.sip_inputs
            invested = sip_result["total_invested"]
            corpus   = sip_result["estimated_corpus"]
            gain     = sip_result["wealth_gain"]
            abs_ret  = sip_result["absolute_return_pct"]

            r1, r2, r3 = st.columns(3)
            for col, label, val in [
                (r1, "Total Invested", fmt_inr(invested)),
                (r2, "Est. Corpus",    fmt_inr(corpus)),
                (r3, "Wealth Gain",    fmt_inr(gain)),
            ]:
                with col:
                    st.markdown(
                        f'<div class="metric-card">'
                        f'<div class="metric-label">{label}</div>'
                        f'<div class="metric-value" style="font-size:1.1rem">{val}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

            # Growth projection chart
            r           = (expected_ret / 100) / 12
            years_range = list(range(0, duration_yrs + 1))
            invested_vals, corpus_vals = [], []
            for y in years_range:
                n = y * 12
                invested_vals.append(monthly_amt * n)
                corpus_vals.append(
                    monthly_amt * n if r == 0
                    else monthly_amt * (((1 + r) ** n - 1) / r) * (1 + r)
                )

            fig_sip = go.Figure()
            fig_sip.add_trace(go.Scatter(
                x=years_range, y=corpus_vals,
                name="Estimated Corpus",
                fill="tozeroy",
                fillcolor="rgba(0,229,160,0.08)",
                line=dict(color="#00e5a0", width=2),
            ))
            fig_sip.add_trace(go.Scatter(
                x=years_range, y=invested_vals,
                name="Amount Invested",
                fill="tozeroy",
                fillcolor="rgba(61,111,255,0.08)",
                line=dict(color="#3d6fff", width=2, dash="dot"),
            ))
            fig_sip.update_layout(
                **PLOTLY_LAYOUT,
                height=300,
                title=dict(
                    text=f"₹{monthly_amt:,}/mo · {expected_ret}% · {duration_yrs}Y",
                    font=dict(family="Syne, sans-serif", size=13, color="#e8eaf0"),
                    x=0.01,
                ),
                xaxis_title="Years",
                yaxis_title="Value (₹)",
            )
            st.plotly_chart(fig_sip, use_container_width=True)

            st.markdown(
                f'<div class="disclaimer">'
                f'Absolute Return: <b>{abs_ret}%</b> over {duration_yrs} years. '
                f'{sip_result["disclaimer"]}</div>',
                unsafe_allow_html=True,
            )


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 4 – Portfolio Tracker
# ═══════════════════════════════════════════════════════════════════════════════
with tab_portfolio:
    st.markdown('<div class="section-title">Portfolio Tracker</div>', unsafe_allow_html=True)

    import requests
    import pandas as pd
    import plotly.express as px

    # ---------------- USER INPUT ----------------
    user_id = st.text_input("User ID", value="demo_user")

    # ---------------- ADD STOCK ----------------
    with st.expander("➕ Add Holding"):
        pa, pb, pc, pd_ = st.columns(4)

        with pa:
            pf_sym = st.text_input("Symbol", placeholder="RELIANCE")

        with pb:
            pf_qty = st.number_input("Quantity", min_value=1, value=10)

        with pc:
            pf_avg = st.number_input("Avg Buy Price (₹)", min_value=0.01, value=100.0)

        with pd_:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Add", use_container_width=True):
                if pf_sym.strip():
                    res = requests.post(
                        "http://127.0.0.1:8000/portfolio/add",
                        json={
                            "user_id": user_id,
                            "symbol": pf_sym,
                            "qty": pf_qty,
                            "buy_price": pf_avg
                        }
                    )
                    if res.status_code == 200:
                        st.success(f"Added {pf_sym.upper()}")
                        st.rerun()
                    else:
                        st.error("Failed to add stock")

    # ---------------- FETCH PORTFOLIO ----------------
    res = requests.get(f"http://127.0.0.1:8000/portfolio/{user_id}")

    if res.status_code != 200:
        st.error("Failed to fetch portfolio")
        st.stop()

    json_data = res.json()
    data = json_data.get("stocks", [])

    if not data:
        st.info("No holdings yet. Add stocks above.")
        st.stop()

    # ---------------- PROCESS DATA ----------------
    rows = []
    total_invested = 0
    total_current = 0

    for stock in data:
        sym = stock["symbol"]
        price = stock.get("price", 0)
        value = stock.get("value", 0)
        pnl = stock.get("pnl", 0)

        invested = value - pnl

        total_invested += invested
        total_current += value

        pnl_pct = (pnl / invested * 100) if invested else 0

        rows.append({
            "Symbol": sym,
            "Qty": round(value / price) if price else 0,
            "Avg Price": f"₹{(invested / (value / price)):.2f}" if price else "₹0",
            "LTP": f"₹{price:.2f}",
            "Invested": f"₹{invested:,.0f}",
            "Current": f"₹{value:,.0f}",
            "P&L": pnl,
            "P&L %": pnl_pct
        })

    total_pnl = total_current - total_invested
    total_pnl_pct = (total_pnl / total_invested * 100) if total_invested else 0

    # ---------------- SUMMARY ----------------
    sm1, sm2, sm3, sm4 = st.columns(4)

    for col, label, val in [
        (sm1, "Total Invested", f"₹{total_invested:,.0f}"),
        (sm2, "Current Value", f"₹{total_current:,.0f}"),
        (sm3, "Total P&L", f"₹{total_pnl:,.0f}"),
        (sm4, "Return %", f"{total_pnl_pct:+.2f}%"),
    ]:
        with col:
            color = "#00e5a0" if total_pnl >= 0 else "#ff4d6d"
            st.markdown(
                f'<div class="metric-card">'
                f'<div class="metric-label">{label}</div>'
                f'<div class="metric-value" style="font-size:1.1rem;color:{color}">{val}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown("")

    # ---------------- PIE + TABLE ----------------
    pie_col, table_col = st.columns([1, 2])

    with pie_col:
        symbols = [r["Symbol"] for r in rows]
        currents = [float(r["Current"].replace("₹", "").replace(",", "")) for r in rows]

        PALETTE = [
            "#00e5a0", "#3d6fff", "#ff4d6d", "#f5a623",
            "#b06aff", "#00c8e0", "#ff8c42", "#a8ff78",
            "#f953c6", "#43e97b",
        ]
        colors    = [PALETTE[i % len(PALETTE)] for i in range(len(symbols))]
        total_val = sum(currents)

        fig_pie = go.Figure(go.Pie(
            labels=symbols,
            values=currents,
            hole=0.62,
            marker=dict(
                colors=colors,
                line=dict(color="#0d0f14", width=3),
            ),
            textinfo="label+percent",
            textfont=dict(family="DM Mono, monospace", size=11, color="#e8eaf0"),
            hovertemplate="<b>%{label}</b><br>₹%{value:,.0f}<br>%{percent}<extra></extra>",
            direction="clockwise",
            sort=True,
        ))

        # Build layout by merging PLOTLY_LAYOUT first, then overriding margin
        # to avoid "multiple values for keyword argument 'margin'" error.
        pie_layout = {
            **PLOTLY_LAYOUT,
            "height": 320,
            "showlegend": False,
            "margin": dict(l=10, r=10, t=40, b=10),
            "title": dict(
                text="Portfolio Allocation",
                font=dict(family="Syne, sans-serif", size=13, color="#e8eaf0"),
                x=0.01,
            ),
            "annotations": [
                dict(
                    text=f"<b>₹{total_val:,.0f}</b><br><span style='font-size:10px'>Total Value</span>",
                    x=0.5, y=0.5,
                    font=dict(family="Syne, sans-serif", size=13, color="#e8eaf0"),
                    showarrow=False,
                    align="center",
                )
            ],
        }
        fig_pie.update_layout(**pie_layout)
        st.plotly_chart(fig_pie, use_container_width=True)

    with table_col:
        header = "<tr>" + "".join(
            f"<th>{h}</th>" for h in ["Symbol", "Qty", "Avg Price", "LTP", "Invested", "Current", "P&L", "P&L %"]
        ) + "</tr>"

        table_rows = ""
        for r in rows:
            cls = "pos" if r["P&L"] >= 0 else "neg"
            table_rows += (
                f"<tr>"
                f"<td>{r['Symbol']}</td>"
                f"<td>{r['Qty']}</td>"
                f"<td>{r['Avg Price']}</td>"
                f"<td>{r['LTP']}</td>"
                f"<td>{r['Invested']}</td>"
                f"<td>{r['Current']}</td>"
                f"<td class='{cls}'>₹{r['P&L']:+,.0f}</td>"
                f"<td class='{cls}'>{r['P&L %']:+.2f}%</td>"
                f"</tr>"
            )

        st.markdown(
            f"<table class='pf-table'><thead>{header}</thead><tbody>{table_rows}</tbody></table>",
            unsafe_allow_html=True,
        )

    # ---------------- REFRESH ----------------
    if st.button("🔄 Refresh"):
        st.rerun()

    # ---------------- CLEAR ----------------
    if st.button("🗑️ Clear Portfolio"):
        requests.delete(f"http://127.0.0.1:8000/portfolio/{user_id}")
        st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 5 – Mutual Funds
# ═══════════════════════════════════════════════════════════════════════════════
with tab_mf:
    st.markdown('<div class="section-title">Mutual Fund Explorer</div>', unsafe_allow_html=True)

    # ── Session state for MF tab ──────────────────────────────────────────────
    for _k, _v in {
        "mf_search_results": [],
        "mf_selected_code":  None,
        "mf_selected_name":  "",
        "mf_nav_data":       None,
        "mf_search_query":   "",
    }.items():
        if _k not in st.session_state:
            st.session_state[_k] = _v

    # ── Search row ────────────────────────────────────────────────────────────
    mf_c1, mf_c2 = st.columns([3, 1])
    with mf_c1:
        mf_query = st.text_input(
            "Search Fund",
            placeholder="e.g. HDFC Top 100, SBI Bluechip, Axis Small Cap...",
            label_visibility="collapsed",
            key="mf_query_input",
        )
    with mf_c2:
        mf_search_btn = st.button("Search", use_container_width=True, key="mf_search_btn")

    if mf_search_btn and mf_query.strip():
        with st.spinner("Searching mutual funds..."):
            results, serr = api_get("/mf/search", params={"q": mf_query.strip()})
        if serr:
            st.error(f"Search error: {serr}")
        elif results:
            st.session_state.mf_search_results = results
            st.session_state.mf_search_query   = mf_query.strip()
            st.session_state.mf_nav_data        = None
            st.session_state.mf_selected_code   = None
        else:
            st.info("No mutual funds found. Try a different keyword.")

    # ── Fund picker ───────────────────────────────────────────────────────────
    if st.session_state.mf_search_results:
        fund_options = {
            f"{f.get('schemeName', 'Unknown')} [{f.get('schemeCode')}]": str(f.get("schemeCode"))
            for f in st.session_state.mf_search_results[:15]
        }
        selected_label = st.selectbox(
            "Select Fund",
            options=list(fund_options.keys()),
            key="mf_fund_picker",
        )
        selected_code = fund_options[selected_label]

        load_btn = st.button("Load NAV & Details", use_container_width=False, key="mf_load_btn")

        if load_btn:
            with st.spinner("Fetching NAV data..."):
                nav_resp, nerr = api_get(f"/mf/nav/{selected_code}")
            if nerr:
                st.error(f"NAV fetch error: {nerr}")
            elif nav_resp:
                st.session_state.mf_nav_data      = nav_resp
                st.session_state.mf_selected_code = selected_code
                st.session_state.mf_selected_name = selected_label

    # ── NAV details + chart ───────────────────────────────────────────────────
    mf_data = st.session_state.mf_nav_data

    if mf_data:
        meta     = mf_data.get("meta", {})
        nav_list = mf_data.get("data", [])

        # ── Info cards ───────────────────────────────────────────────────────
        latest_nav  = float(nav_list[0]["nav"])  if nav_list else 0
        latest_date = nav_list[0]["date"]         if nav_list else "—"

        # 1-month return: compare latest NAV vs NAV ~22 trading days ago
        ret_1m = None
        if len(nav_list) >= 22:
            try:
                nav_22 = float(nav_list[21]["nav"])
                ret_1m = round((latest_nav - nav_22) / nav_22 * 100, 2)
            except Exception:
                pass

        # 1-year return: compare latest NAV vs NAV ~252 trading days ago
        ret_1y = None
        if len(nav_list) >= 252:
            try:
                nav_252 = float(nav_list[251]["nav"])
                ret_1y  = round((latest_nav - nav_252) / nav_252 * 100, 2)
            except Exception:
                pass

        ci1, ci2, ci3, ci4 = st.columns(4)
        for col, label, val, colored in [
            (ci1, "Latest NAV",       f"₹{latest_nav:,.4f}",               False),
            (ci2, "As of Date",       latest_date,                          False),
            (ci3, "1-Month Return",   f"{ret_1m:+.2f}%" if ret_1m is not None else "—", True),
            (ci4, "1-Year Return",    f"{ret_1y:+.2f}%" if ret_1y is not None else "—", True),
        ]:
            with col:
                if colored and ret_1m is not None and label == "1-Month Return":
                    vcolor = "#00e5a0" if ret_1m >= 0 else "#ff4d6d"
                elif colored and ret_1y is not None and label == "1-Year Return":
                    vcolor = "#00e5a0" if ret_1y >= 0 else "#ff4d6d"
                else:
                    vcolor = "var(--text)"
                st.markdown(
                    f'<div class="metric-card">'
                    f'<div class="metric-label">{label}</div>'
                    f'<div class="metric-value" style="font-size:1rem;color:{vcolor}">{val}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        st.markdown("")

        # ── Fund meta info ────────────────────────────────────────────────────
        with st.expander("📋 Fund Details", expanded=True):
            d1, d2 = st.columns(2)
            with d1:
                st.write(f"**Fund House:** {meta.get('fund_house', '—')}")
                st.write(f"**Scheme Type:** {meta.get('scheme_type', '—')}")
            with d2:
                st.write(f"**Category:** {meta.get('scheme_category', '—')}")
                st.write(f"**Scheme Code:** {st.session_state.mf_selected_code}")

        # ── NAV history chart ─────────────────────────────────────────────────
        st.markdown('<div class="section-title">NAV History</div>', unsafe_allow_html=True)

        period_opts = {"1 Month": 22, "3 Months": 66, "6 Months": 132, "1 Year": 252, "3 Years": 756, "All": len(nav_list)}
        period_choice = st.select_slider("Chart Period", options=list(period_opts.keys()), value="1 Year")
        n_points = min(period_opts[period_choice], len(nav_list))

        chart_slice = nav_list[:n_points]
        chart_slice = [r for r in chart_slice if r.get("nav") and r["nav"] != "0.0000"]

        if chart_slice:
            df_nav = pd.DataFrame(chart_slice)
            df_nav["date"] = pd.to_datetime(df_nav["date"], dayfirst=True, errors="coerce")
            df_nav["nav"]  = pd.to_numeric(df_nav["nav"], errors="coerce")
            df_nav = df_nav.dropna().sort_values("date")

            nav_min = df_nav["nav"].min()
            nav_max = df_nav["nav"].max()
            fill_color = "rgba(0,229,160,0.08)" if df_nav["nav"].iloc[-1] >= df_nav["nav"].iloc[0] else "rgba(255,77,109,0.08)"
            line_color  = "#00e5a0"              if df_nav["nav"].iloc[-1] >= df_nav["nav"].iloc[0] else "#ff4d6d"

            fig_nav = go.Figure()
            fig_nav.add_trace(go.Scatter(
                x=df_nav["date"],
                y=df_nav["nav"],
                name="NAV",
                fill="tozeroy",
                fillcolor=fill_color,
                line=dict(color=line_color, width=2),
                hovertemplate="<b>%{x|%d %b %Y}</b><br>NAV: ₹%{y:,.4f}<extra></extra>",
            ))
            fig_nav.update_layout(
                **PLOTLY_LAYOUT,
                height=360,
                title=dict(
                    text=f"{meta.get('scheme_name', '')}  ·  {period_choice}",
                    font=dict(family="Syne, sans-serif", size=13, color="#e8eaf0"),
                    x=0.01,
                ),
                xaxis_title="Date",
                yaxis_title="NAV (₹)",
                yaxis=dict(
                    range=[nav_min * 0.97, nav_max * 1.03],
                    gridcolor="#252a38",
                    showgrid=True,
                    zeroline=False,
                ),
            )
            st.plotly_chart(fig_nav, use_container_width=True)

        # ── Recent NAV table ──────────────────────────────────────────────────
        st.markdown('<div class="section-title">Recent NAV (Last 10 Days)</div>', unsafe_allow_html=True)
        recent_10 = [r for r in nav_list[:10] if r.get("nav") and r["nav"] != "0.0000"]
        if recent_10:
            hdr = "<tr><th>Date</th><th>NAV (₹)</th><th>Change</th></tr>"
            rows_html = ""
            for i, row in enumerate(recent_10):
                nav_val = float(row["nav"])
                if i < len(recent_10) - 1:
                    try:
                        prev_val = float(recent_10[i + 1]["nav"])
                        chg      = nav_val - prev_val
                        chg_pct  = (chg / prev_val) * 100
                        chg_str  = f'<span class="{"pos" if chg >= 0 else "neg"}">{chg:+.4f} ({chg_pct:+.2f}%)</span>'
                    except Exception:
                        chg_str = "—"
                else:
                    chg_str = "—"
                rows_html += (
                    f"<tr>"
                    f"<td>{row['date']}</td>"
                    f"<td>₹{nav_val:,.4f}</td>"
                    f"<td>{chg_str}</td>"
                    f"</tr>"
                )
            st.markdown(
                f"<table class='pf-table'><thead>{hdr}</thead><tbody>{rows_html}</tbody></table>",
                unsafe_allow_html=True,
            )

    elif not st.session_state.mf_search_results:
        st.info("Search for a mutual fund above to get started.")



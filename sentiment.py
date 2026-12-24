import yfinance as yf
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
from utils import normalise_symbol

# --------- Load FinBERT once at module level -----------------------
print("[FinBERT] Loading model (downloads of first run ~500MB)....")

tokenizer = AutoTokenizer.from_pretrained("ProsusAI/finbert")
model = AutoModelForSequenceClassification.from_pretrained("ProsusAI/finbert")

sentiment_pipe = pipeline(
    "text-classification",
    model = model,
    tokenizer=tokenizer,
    top_k = None        # return all 3 scores (positive/negative/neutral)
)
print("[FinBERT] Model ready ✓")



# --------- Heleper -------------------------------------------------
LABEL_EMOJI = {
    "positive": "🟢",
    "negative": "🔴",
    "neutral":  "⚪",
}

def truncate(text: str, max_tokens: int = 500) -> str:
    """FinBERT max input is 512 tokens — truncate long texts."""
    words = text.split()
    return " ".join(words[:max_tokens])


def analyse_text(text: str) -> dict:

    truncated = truncate(text)
    results = sentiment_pipe(truncated)[0]  # list of {label, score}

    scores = {r["label"].lower(): round(r["score"], 4) for r in results}
    top    = max(scores, key=scores.get)

    return {
        "label":      top,
        "score":      scores[top],
        "all_scores": scores,
        "emoji":      LABEL_EMOJI.get(top, "⚪"),
    }


def get_stock_sentiment(symbol: str, max_news: int = 10) -> dict:
 
    sym = normalise_symbol(symbol)
    ticker = yf.Ticker(sym)
    news = ticker.news or []

    if not news:
        return {
            "symbol":    sym,
            "error":     "No news found for this symbol.",
            "articles":  [],
            "aggregate": None,
        }
    
    articles = []
    for item in news[:max_news]:
        # yfinance ≥ 0.2.44 wraps everything under a "content" key
        content = item.get("content") or item  # fall back to flat item for older versions

        title     = content.get("title", "")
        summary   = content.get("summary", "") or content.get("description", "")
        
        # Publisher: new structure → content.provider.displayName
        provider  = content.get("provider") or {}
        publisher = provider.get("displayName") or item.get("publisher", "Unknown")

        # Link: new structure → content.canonicalUrl.url
        canon_url = content.get("canonicalUrl") or {}
        link      = canon_url.get("url") or content.get("url") or item.get("link", "")

        text = f"{title}. {summary}".strip(". ")  # avoid analysing ". " when both empty

        if not text or len(text) < 10:  # skip near-empty strings
            continue

        sentiment = analyse_text(text)
        articles.append({
            "title":      title,
            "publisher":  publisher,
            "link":       link,
            "label":      sentiment["label"],
            "score":      sentiment["score"],
            "emoji":      sentiment["emoji"],
            "all_scores": sentiment["all_scores"],
        })
 
    if not articles:
        return {"symbol": sym, "error": "Could not analyse news.", "articles": [], "aggregate": None}
 
    # Aggregate: average scores across all articles
    agg = {"positive": 0.0, "negative": 0.0, "neutral": 0.0}
    for a in articles:
        for k in agg:
            agg[k] += a["all_scores"].get(k, 0.0)
 
    n = len(articles)
    agg = {k: round(v / n, 4) for k, v in agg.items()}
    overall = max(agg, key=agg.get)
 
    # Count labels
    label_counts = {"positive": 0, "negative": 0, "neutral": 0}
    for a in articles:
        label_counts[a["label"]] = label_counts.get(a["label"], 0) + 1
 
    return {
        "symbol":      sym,
        "total_news":  len(articles),
        "aggregate": {
            "label":        overall,
            "emoji":        LABEL_EMOJI.get(overall, "⚪"),
            "avg_scores":   agg,
            "label_counts": label_counts,
        },
        "articles": articles,
    }

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import quote_plus
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

import requests

EASTERN = ZoneInfo("America/New_York")
REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    )
}
GOOGLE_FINANCE_URL = "https://www.google.com/finance/quote/.DJI:INDEXDJX"
STOCK_ANALYSIS_MOVERS_URLS = {
    "gainers": "https://stockanalysis.com/markets/gainers/",
    "losers": "https://stockanalysis.com/markets/losers/",
}
INDEX_SYMBOLS = {".DJI", ".IXIC", ".INX"}
INDEX_ORDER = [".DJI", ".IXIC", ".INX"]
INDEX_LABELS = {
    ".DJI": "Dow Jones",
    ".IXIC": "Nasdaq Composite",
    ".INX": "S&P 500",
}
PREFERRED_NEWS_SOURCES = (
    "Reuters",
    "Associated Press",
    "AP News",
    "Bloomberg",
    "CNBC",
    "Wall Street Journal",
    "WSJ",
    "Yahoo Finance",
    "Morningstar",
    "MarketWatch",
    "NPR",
    "Barron's",
    "Investor's Business Daily",
    "Fortune",
)
DEFAULT_MIN_MARKET_CAP = 100_000_000


class MarketDataError(RuntimeError):
    """Raised when a market data source cannot be parsed."""


def fetch_market_snapshot(
    movers_count: int = 5,
    news_limit: int = 5,
    min_market_cap: float = DEFAULT_MIN_MARKET_CAP,
) -> dict[str, Any]:
    google_html = _fetch_text(GOOGLE_FINANCE_URL)
    indices = fetch_major_indexes(google_html=google_html)
    news = fetch_market_news(google_html=google_html, limit=news_limit)

    snapshot = {
        "generated_at": datetime.now(EASTERN),
        "indices": indices,
        "gainers": fetch_top_movers("gainers", limit=movers_count, min_market_cap=min_market_cap),
        "losers": fetch_top_movers("losers", limit=movers_count, min_market_cap=min_market_cap),
        "news": news,
        "min_market_cap": min_market_cap,
    }
    snapshot["tone"] = infer_market_tone(indices)
    snapshot["news_summary"] = summarize_market_news(news)
    return snapshot


def fetch_major_indexes(google_html: str | None = None) -> list[dict[str, Any]]:
    html = google_html or _fetch_text(GOOGLE_FINANCE_URL)
    dataset = _extract_google_dataset(html, "0")

    quotes: dict[str, dict[str, Any]] = {}
    for item in _walk_lists(dataset):
        quote = _quote_from_google_item(item)
        if not quote:
            continue
        symbol = quote["symbol"]
        if symbol in INDEX_SYMBOLS:
            quotes[symbol] = quote

    missing = [symbol for symbol in INDEX_ORDER if symbol not in quotes]
    if missing:
        raise MarketDataError(f"Could not parse all major indexes from Google Finance: {', '.join(missing)}")

    return [quotes[symbol] for symbol in INDEX_ORDER]


def fetch_market_news(google_html: str | None = None, limit: int = 5) -> list[dict[str, Any]]:
    html = google_html or _fetch_text(GOOGLE_FINANCE_URL)
    try:
        articles = _extract_google_finance_articles(html, dataset_id="18")
    except MarketDataError:
        articles = []
    articles.extend(_fetch_google_news_rss(limit=limit * 4))

    cutoff_ts = int((datetime.now(timezone.utc) - timedelta(days=2)).timestamp())
    recent_articles = [
        article for article in articles if not article.get("published_ts") or int(article.get("published_ts", 0)) >= cutoff_ts
    ]

    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    ranked_articles = sorted(
        recent_articles,
        key=lambda item: (_news_source_rank(item.get("source", "")), -(item.get("published_ts", 0) or 0)),
    )

    for article in ranked_articles:
        key = article.get("title", "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        deduped.append(article)
        if len(deduped) >= limit:
            break

    return deduped


def fetch_top_movers(kind: str, limit: int = 5, min_market_cap: float = DEFAULT_MIN_MARKET_CAP) -> list[dict[str, Any]]:
    if kind not in STOCK_ANALYSIS_MOVERS_URLS:
        raise ValueError(f"Unsupported mover type: {kind}")

    html = _fetch_text(STOCK_ANALYSIS_MOVERS_URLS[kind])
    rows = _extract_stockanalysis_rows(html)

    movers: list[dict[str, Any]] = []
    for row in rows:
        market_cap = _safe_float(row.get("marketCap"))
        if market_cap is None or market_cap < min_market_cap:
            continue

        symbol = str(row.get("s", "")).strip().upper()
        movers.append(
            {
                "symbol": symbol,
                "name": str(row.get("n", "")).strip(),
                "change_pct": float(row.get("change", 0.0)),
                "price": float(row.get("price", 0.0)),
                "price_date": str(row.get("priceDate", "")),
                "volume": _safe_int(row.get("volume")),
                "market_cap": market_cap,
                "url": f"https://stockanalysis.com/stocks/{symbol.lower()}/" if symbol else STOCK_ANALYSIS_MOVERS_URLS[kind],
            }
        )
        if len(movers) >= limit:
            break
    return movers


def infer_market_tone(indices: list[dict[str, Any]]) -> str:
    if not indices:
        return "Market snapshot unavailable."

    negatives = sum(1 for item in indices if item["pct_change"] < 0)
    positives = sum(1 for item in indices if item["pct_change"] > 0)
    strongest = max(indices, key=lambda item: item["pct_change"])
    weakest = min(indices, key=lambda item: item["pct_change"])

    if negatives == len(indices):
        return f"Risk-off close, led by {weakest['display_name']} weakness."
    if positives == len(indices):
        return f"Broadly positive close, led by {strongest['display_name']} strength."
    return f"Mixed close, with {strongest['display_name']} strongest and {weakest['display_name']} weakest."


def summarize_market_news(articles: list[dict[str, Any]], limit: int = 3) -> list[str]:
    if not articles:
        return ["No market-news summary could be generated from the current sources."]

    themes = [
        (
            "tech_ai",
            ("ai", "artificial intelligence", "tech", "nasdaq", "chip", "semiconductor", "valuation"),
            "Tech and AI sentiment dominated the tape, with headlines focused on Nasdaq weakness, AI spending, and valuation concerns.",
        ),
        (
            "fed_rates",
            ("fed", "rate", "rates", "yield", "hawkish", "inflation", "treasury"),
            "Fed and rate worries were also part of the setup, with several stories tying market pressure to yields, inflation, or hawkish expectations.",
        ),
        (
            "energy_geo",
            ("oil", "iran", "hormuz", "middle east", "geopolitical", "crude"),
            "Energy and geopolitics remained in the background, especially where oil or Middle East developments were mentioned.",
        ),
        (
            "economy",
            ("economy", "jobs", "consumer", "growth", "recession", "soft landing"),
            "Macro growth concerns were still in play, with some headlines pointing to the economy, jobs, or recession risk.",
        ),
        (
            "company_news",
            ("earnings", "guidance", "deal", "merger", "ipo", "profit"),
            "Company-specific catalysts were part of the move set too, including earnings, guidance, or deal-related headlines.",
        ),
    ]

    text_blobs = [f"{item.get('title', '')} {item.get('summary', '')}".lower() for item in articles]
    ranked: list[tuple[int, str]] = []
    theme_text: dict[str, str] = {}

    for theme_name, keywords, sentence in themes:
        hits = sum(1 for blob in text_blobs if any(keyword in blob for keyword in keywords))
        if hits:
            ranked.append((hits, theme_name))
            theme_text[theme_name] = sentence

    ranked.sort(key=lambda item: item[0], reverse=True)
    if ranked:
        return [theme_text[name] for _, name in ranked[:limit]]

    bullets: list[str] = []
    for article in articles[:limit]:
        source = article.get("source") or "Source unavailable"
        bullets.append(f"{source}: {article.get('title', '').strip()}")
    return bullets


def _fetch_text(url: str) -> str:
    response = requests.get(url, headers=REQUEST_HEADERS, timeout=30)
    response.raise_for_status()
    return response.text


def _extract_google_finance_articles(html: str, dataset_id: str) -> list[dict[str, Any]]:
    articles: list[dict[str, Any]] = []
    seen: set[str] = set()

    for current_dataset_id in _discover_google_dataset_ids(html, preferred=dataset_id):
        try:
            dataset = _extract_google_dataset(html, current_dataset_id)
        except MarketDataError:
            continue

        for item in _walk_lists(dataset):
            if not _looks_like_article(item):
                continue
            published_ts = _safe_int(item[4]) or 0
            summary = ""
            if item and isinstance(item[-1], str):
                summary = item[-1].strip()

            article = {
                "title": item[1].strip(),
                "url": item[0].strip(),
                "source": item[2].strip(),
                "published_ts": published_ts,
                "published_at": _format_timestamp(published_ts),
                "summary": summary,
            }
            key = (article["url"] or article["title"]).strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            articles.append(article)

    if not articles:
        raise MarketDataError("Google Finance news articles could not be found in any page dataset")

    return articles


def _discover_google_dataset_ids(html: str, preferred: str | None = None) -> list[str]:
    dataset_ids: list[str] = []
    seen: set[str] = set()

    if preferred:
        dataset_ids.append(preferred)
        seen.add(preferred)

    for dataset_id in re.findall(r"AF_initDataCallback\(\{key: 'ds:(\d+)'", html):
        if dataset_id in seen:
            continue
        seen.add(dataset_id)
        dataset_ids.append(dataset_id)

    return dataset_ids


def _fetch_google_news_rss(limit: int = 10) -> list[dict[str, Any]]:
    query = '(Dow OR Nasdaq OR "S&P 500" OR "stock market") when:1d'
    url = f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=en-US&gl=US&ceid=US:en"
    xml_text = _fetch_text(url)
    root = ET.fromstring(xml_text)

    articles: list[dict[str, Any]] = []
    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        source = ""
        source_node = item.find("source")
        if source_node is not None:
            source = (source_node.text or "").strip()
        published_text = (item.findtext("pubDate") or "").strip()
        published_ts = 0
        if published_text:
            try:
                published_ts = int(parsedate_to_datetime(published_text).timestamp())
            except Exception:
                published_ts = 0
        articles.append(
            {
                "title": title,
                "url": link,
                "source": source,
                "published_ts": published_ts,
                "published_at": _format_timestamp(published_ts) if published_ts else published_text,
                "summary": "",
            }
        )
    return articles


def _extract_google_dataset(html: str, dataset_id: str) -> Any:
    marker = f"AF_initDataCallback({{key: 'ds:{dataset_id}'"
    marker_index = html.find(marker)
    if marker_index == -1:
        raise MarketDataError(f"Google Finance dataset ds:{dataset_id} not found")

    data_index = html.find("data:", marker_index)
    if data_index == -1:
        raise MarketDataError(f"Google Finance dataset ds:{dataset_id} has no data section")

    start = html.find("[", data_index)
    if start == -1:
        raise MarketDataError(f"Google Finance dataset ds:{dataset_id} has no JSON payload")

    payload = _extract_balanced_text(html, start)
    return json.loads(payload)


def _extract_stockanalysis_rows(html: str) -> list[dict[str, Any]]:
    anchor = html.find('index:"stock-movers"')
    if anchor == -1:
        raise MarketDataError("StockAnalysis movers payload was not found")

    data_index = html.find("data:[", anchor)
    if data_index == -1:
        raise MarketDataError("StockAnalysis movers data section was not found")

    start = html.find("[", data_index)
    payload = _extract_balanced_text(html, start)
    payload = re.sub(r'([{,])\s*([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', payload)
    payload = re.sub(
        r'(?<=[:\[,])\s*(-?)\.(\d+)',
        lambda match: f" {'-0.' if match.group(1) else '0.'}{match.group(2)}",
        payload,
    )
    return json.loads(payload)


def _extract_balanced_text(text: str, start_index: int) -> str:
    opening = text[start_index]
    closing = "]" if opening == "[" else "}"
    depth = 0
    in_string = False
    string_char = ""
    escaped = False

    for index in range(start_index, len(text)):
        char = text[index]

        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == string_char:
                in_string = False
            continue

        if char in {'"', "'"}:
            in_string = True
            string_char = char
            continue

        if char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return text[start_index : index + 1]

    raise MarketDataError("Could not extract balanced payload from source HTML")


def _walk_lists(value: Any):
    if isinstance(value, list):
        yield value
        for item in value:
            yield from _walk_lists(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _walk_lists(item)


def _quote_from_google_item(item: list[Any]) -> dict[str, Any] | None:
    if not isinstance(item, list) or len(item) < 8:
        return None
    if not isinstance(item[1], list) or len(item[1]) != 2:
        return None
    if not isinstance(item[2], str):
        return None
    if not isinstance(item[5], list) or len(item[5]) < 3:
        return None

    symbol = item[1][0]
    if symbol not in INDEX_SYMBOLS:
        return None

    change_block = item[5]
    return {
        "symbol": symbol,
        "display_name": INDEX_LABELS.get(symbol, item[2]),
        "full_name": item[2],
        "value": _safe_float(change_block[0]) or 0.0,
        "change": _safe_float(change_block[1]) or 0.0,
        "pct_change": _safe_float(change_block[2]) or 0.0,
        "previous_close": _safe_float(item[7]),
        "quote": f"{symbol}:{item[1][1]}",
    }


def _looks_like_article(item: list[Any]) -> bool:
    return (
        isinstance(item, list)
        and len(item) >= 5
        and isinstance(item[0], str)
        and item[0].startswith("http")
        and isinstance(item[1], str)
        and isinstance(item[2], str)
    )


def _safe_float(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _safe_int(value: Any) -> int | None:
    try:
        if value is None or value == "":
            return None
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _news_source_rank(source: str) -> int:
    source_lower = source.lower()
    for index, preferred in enumerate(PREFERRED_NEWS_SOURCES):
        if preferred.lower() in source_lower:
            return index
    return len(PREFERRED_NEWS_SOURCES) + 1



def _format_timestamp(timestamp: int) -> str:
    if not timestamp:
        return ""
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).astimezone(EASTERN).strftime("%Y-%m-%d %I:%M %p ET")

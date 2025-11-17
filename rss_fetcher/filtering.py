# rss_fetcher/filtering.py

from typing import List, Dict, Any

from .db import init_db, get_recent_items


STOP_TITLE_KEYWORDS = [
    "price prediction",
    "bullrun",
    "bull run",
    "gigachad",
    "[live]",
    "what does he know",
    "face-melting",
    "face melting",
]

PRESS_RELEASE_MARKERS = [
    "[press release",
    "press release",
]

GOOD_KEYWORDS = [
    # core majors
    "bitcoin",
    "btc",
    "ethereum",
    "eth",
    "monero",
    "xmr",

    # markets, etf, macro
    "etf",
    "spot etf",
    "stablecoin",
    "stablecoins",
    "inflation",
    "interest rate",

    # regulators and enforcement
    "sec",
    "cftc",
    "ecb",
    "fed",
    "doj",
    "regulator",
    "regulation",
    "lawsuit",
    "fine",
    "ban",

    # infra, big players
    "binance",
    "coinbase",
    "blackrock",
    "fidelity",

    # risk and security
    "hack",
    "exploit",
    "rug pull",
    "money laundering",
    "aml",
    "sanction",
]


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    return value.strip().lower()


def is_press_release(title: str, summary: str) -> bool:
    combined = f"{title} {summary}"
    return any(marker in combined for marker in PRESS_RELEASE_MARKERS)


def is_clickbait(title: str) -> bool:
    return any(kw in title for kw in STOP_TITLE_KEYWORDS)


def has_good_keyword(title: str, summary: str) -> bool:
    combined = f"{title} {summary}"
    return any(kw in combined for kw in GOOD_KEYWORDS)


def filter_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Apply a coarse filter to items:
    - remove obvious clickbait
    - remove press releases
    - keep only items that mention important crypto topics
    """
    kept: List[Dict[str, Any]] = []

    for item in items:
        title = normalize_text(item.get("title"))
        summary = normalize_text(item.get("summary"))

        if not title and not summary:
            continue

        if is_press_release(title, summary):
            continue

        if is_clickbait(title):
            continue

        if not has_good_keyword(title, summary):
            continue

        kept.append(item)

    return kept


def format_item(item: Dict[str, Any]) -> str:
    """
    Simple console formatter for filtered items.
    """
    title = (item.get("title") or "").strip()
    source = item.get("source") or "unknown"
    published = item.get("published") or ""
    link = item.get("link") or ""
    item_id = item.get("id")

    lines: List[str] = []

    lines.append(f"[{item_id}] [{source}] {published}")
    lines.append(f"  {title}")
    if link:
        lines.append(f"  {link}")

    summary = (item.get("summary") or "").strip()
    if summary:
        short = summary.replace("\n", " ").strip()
        if len(short) > 200:
            short = short[:197] + "..."
        lines.append(f"  {short}")

    return "\n".join(lines)


def preview_filtered(
    hours: int = 8,
    limit_raw: int = 50,
    limit_kept: int = 20,
) -> None:
    """
    Fetch recent items, apply coarse filter, print result.

    - hours: look back window for fresh items
    - limit_raw: max number of raw items to inspect
    - limit_kept: max number of filtered items to show
    """
    init_db()
    raw_items = get_recent_items(hours=hours, limit=limit_raw)
    filtered = filter_items(raw_items)

    print(
        f"Raw items in last {hours} hours: {len(raw_items)}, "
        f"kept after filter: {len(filtered)}"
    )
    print()

    for idx, item in enumerate(filtered[:limit_kept], start=1):
        print(format_item(item))
        if idx != min(len(filtered), limit_kept):
            print()


if __name__ == "__main__":
    preview_filtered(hours=8, limit_raw=50, limit_kept=20)

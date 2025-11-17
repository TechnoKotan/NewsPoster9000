# rss_fetcher/selector.py

from typing import List

from .db import init_db, get_recent_items


def format_item(item: dict) -> str:
    """
    Format RSS item for console preview.
    Никакой магии, просто красиво печатаем.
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


def preview_recent(hours: int = 6, limit: int = 30) -> None:
    """
    Print recent RSS items for manual inspection.
    """
    init_db()
    items = get_recent_items(hours=hours, limit=limit)

    print(f"Showing {len(items)} items from last {hours} hours:\n")

    for idx, item in enumerate(items, start=1):
        print(format_item(item))
        if idx != len(items):
            print()  # пустая строка между новостями


if __name__ == "__main__":
    # Пока жестко берем последние 6 часов и максимум 30 новостей
    preview_recent(hours=6, limit=30)

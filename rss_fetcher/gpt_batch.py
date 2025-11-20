# rss_fetcher/gpt_batch.py

from __future__ import annotations

import json
import re
from html import unescape
from typing import Any, Dict, List

from .db import init_db, get_recent_items, get_recent_digests
from .filtering import filter_items


def clean_html(text: str | None) -> str:
    """
    Remove basic HTML tags and decode entities.
    This is intentionally simple, because RSS summaries are usually not very complex.
    """
    if not text:
        return ""

    # Remove common tags like <p>, <div>, etc
    cleaned = re.sub(r"<[^>]+>", " ", text)
    # Decode HTML entities
    cleaned = unescape(cleaned)
    # Normalize whitespace
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def truncate(text: str, max_len: int = 400) -> str:
    """
    Truncate text to max_len characters, trying not to cut words in half.
    """
    if len(text) <= max_len:
        return text

    truncated = text[: max_len + 1]
    last_space = truncated.rfind(" ")
    if last_space == -1:
        return truncated[:max_len].rstrip() + "..."
    return truncated[:last_space].rstrip() + "..."


def build_llm_items(
    hours: int = 8,
    limit_raw: int = 50,
    limit_kept: int = 30,
) -> List[Dict[str, Any]]:
    """
    Prepare a list of filtered items in a compact, LLM friendly format.

    Each item will have:
    - id: internal DB id
    - source: feed name
    - published: raw published string
    - title: plain text title
    - summary: cleaned and truncated summary
    - link: url to the article
    """
    init_db()
    raw_items = get_recent_items(hours=hours, limit=limit_raw)
    filtered_items = filter_items(raw_items)

    # Limit how many we actually send to the LLM
    selected = filtered_items[:limit_kept]

    llm_items: List[Dict[str, Any]] = []

    for item in selected:
        title_raw = item.get("title") or ""
        summary_raw = item.get("summary") or ""

        title_clean = clean_html(title_raw)
        summary_clean = clean_html(summary_raw)
        summary_short = truncate(summary_clean, max_len=400)

        llm_items.append(
            {
                "id": item.get("id"),
                "source": item.get("source"),
                "published": item.get("published"),
                "title": title_clean,
                "summary": summary_short,
                "link": item.get("link"),
            }
        )

    return llm_items


def build_llm_payload(
    hours: int = 8,
    limit_raw: int = 50,
    limit_kept: int = 30,
) -> Dict[str, Any]:
    """
    Build a JSON serializable payload with meta and items.
    Это объект который мы передаем в LLM внутри user сообщения.
    Добавляем previous_digests, чтобы модель видела последние выпуски.
    """
    print("")
    print("Building LLM payload...")
    print(f"Hours window: {hours}")
    print(f"Raw limit: {limit_raw}")
    print(f"Kept limit: {limit_kept}")

    items = build_llm_items(hours=hours, limit_raw=limit_raw, limit_kept=limit_kept)
    print(f"LLM items prepared: {len(items)}")

    # Берем последние дайджесты за двое суток, максимум десять штук
    try:
        previous_digests = get_recent_digests(hours=48, limit=20)
    except Exception as exc:
        print("get_recent_digests failed, will continue without previous digests:", exc)
        previous_digests = []

    payload: Dict[str, Any] = {
        "meta": {
            "hours_window": hours,
            "raw_limit": limit_raw,
            "kept_limit": limit_kept,
            "items_count": len(items),
        },
        "items": items,
    }

    if previous_digests:
        print(f"Previous digests attached: {len(previous_digests)}")
        payload["previous_digests"] = previous_digests
    else:
        print("No previous digests attached, table may be empty for now")

    print("LLM payload meta:", payload["meta"])
    return payload




def main() -> None:
    """
    Debug entrypoint.

    Prints the JSON payload that we will later send to the LLM.
    """
    payload = build_llm_payload(hours=8, limit_raw=50, limit_kept=30)

    print(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

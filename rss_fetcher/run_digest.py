# rss_fetcher/run_digest.py

from __future__ import annotations

from dotenv import load_dotenv

from .fetch_rss import fetch_all_feeds
from .gpt_batch import build_llm_payload
from .llm_client import generate_digest
from .telegram_client import send_post_to_telegram


def run_digest_once() -> None:
    """
    Один полный цикл:
    - подтянуть свежие новости
    - собрать payload для ЛЛМ
    - получить дайджест
    - отправить пост в телеграм
    """
    load_dotenv()

    print("Step 1: fetching RSS feeds...")
    fetch_all_feeds()

    print("Step 2: building LLM payload...")
    payload = build_llm_payload(hours=8, limit_raw=50, limit_kept=30)
    items_count = payload["meta"]["items_count"]
    print(f"Payload built, items_count={items_count}")

    if items_count == 0:
        print("No items in selected window, nothing to post.")
        return

    print("Step 3: generating digest via LLM...")
    result = generate_digest(payload=payload)
    post = result["post"]

    print("Step 4: sending to Telegram...")
    api_response = send_post_to_telegram(post)

    print("Done. Telegram message id:", api_response.get("result", {}).get("message_id"))


if __name__ == "__main__":
    run_digest_once()

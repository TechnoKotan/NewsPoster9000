# rss_fetcher/run_digest.py

from __future__ import annotations

from dotenv import load_dotenv

from .fetch_rss import fetch_all_feeds
from .gpt_batch import build_llm_payload
from .llm_client import generate_digest
from .telegram_client import send_post_to_telegram
from .db import save_digest


def run_digest_once() -> None:
    """
    Один полный цикл:
    подтянуть свежие новости
    собрать payload для модели
    получить дайджест
    отправить пост в телеграм
    сохранить выпуск в базу
    """
    load_dotenv()

    print("")
    print("===== digest run started =====")

    print("Step 1: fetching RSS feeds...")
    fetch_all_feeds()
    print("Step 1 done, RSS fetch finished")

    print("Step 2: building LLM payload...")
    payload = build_llm_payload(
    hours=12,
    limit_raw=200,
    limit_kept=100,
)

    meta = payload.get("meta", {})
    items = payload.get("items", [])

    print("Payload meta:", meta)
    print(f"Payload items_count from meta: {meta.get('items_count')}")
    print(f"Payload items list length: {len(items)}")

    if not items:
        print("No items in selected window, nothing to post.")
        print("===== digest run finished, nothing to do =====")
        return

    print("Preview of items that go to LLM:")
    for item in items[:5]:
        title = (item.get("title") or "").strip()
        source = item.get("source")
        print(f"  source={source}  title={title}")

    print("Step 3: generating digest via LLM...")
    result = generate_digest(payload=payload)
    print("Step 3 done, LLM returned digest")

    if "post" not in result:
        raise RuntimeError("LLM result does not contain 'post' field.")

    post = result["post"]

    print("Digest post from LLM:")
    print("  title:", (post.get("title") or "").strip())
    print("  body length:", len(post.get("body") or ""))
    print("  links:", post.get("links") or [])

    print("Step 4: sending to Telegram...")
    api_response = send_post_to_telegram(post)
    print("Step 4 done, Telegram send finished")

    print("Step 5: saving digest to database...")
    save_digest(post)
    print("Step 5 done, digest saved")

    message_id = None
    try:
        message_id = api_response.get("result", {}).get("message_id")
    except Exception:
        pass

    print("Done. Telegram message id:", message_id)
    print("===== digest run finished =====")

    


if __name__ == "__main__":
    run_digest_once()

# rss_fetcher/fetch_rss.py

import sys
from typing import Dict, Any

import feedparser
import requests

from .config import DEBUG, HTTP_TIMEOUT, USER_AGENT
from .feeds import RSS_FEEDS
from .db import init_db, db_session, item_exists, insert_item


def download_feed(url: str) -> bytes:
    """
    Download RSS feed using requests so we get proper TLS handling via certifi.
    """
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.8",
    }
    resp = requests.get(url, headers=headers, timeout=HTTP_TIMEOUT)
    resp.raise_for_status()
    return resp.content


def normalize_entry(entry: Dict[str, Any], source: str) -> Dict[str, Any]:
    """
    Normalize feedparser entry into our internal dict.

    We try to build a stable guid:
    - use "id" or "guid" if present
    - otherwise fall back to "link"
    """
    guid = (
        entry.get("id")
        or entry.get("guid")
        or entry.get("link")
    )

    if not guid:
        # If we do not have any stable identifier, skip this entry later
        return {}

    title = entry.get("title")
    link = entry.get("link")
    published = (
        entry.get("published")
        or entry.get("updated")
        or ""
    )
    summary = entry.get("summary") or entry.get("description") or ""

    return {
        "source": source,
        "guid": guid,
        "title": title,
        "link": link,
        "published": published,
        "summary": summary,
        "raw": entry,
    }


def fetch_feed(source: str, url: str) -> int:
    """
    Fetch single feed and store new items in DB.
    Returns number of new items added.
    """
    try:
        content = download_feed(url)
    except requests.exceptions.SSLError as exc:
        print(
            f"[error] SSL error while fetching {source}: {exc}",
            file=sys.stderr,
        )
        return 0
    except requests.RequestException as exc:
        print(
            f"[error] HTTP error while fetching {source}: {exc}",
            file=sys.stderr,
        )
        return 0

    parsed = feedparser.parse(content)

    if parsed.bozo and DEBUG:
        print(f"[warn] Feed {source} has parse errors: {parsed.bozo_exception}", file=sys.stderr)

    added = 0

    with db_session() as conn:
        for entry in parsed.entries:
            normalized = normalize_entry(entry, source)
            if not normalized:
                continue

            guid = normalized["guid"]

            if item_exists(conn, source, guid):
                continue

            insert_item(conn, normalized)
            added += 1

    return added


def fetch_all_feeds() -> None:
    init_db()
    total_added = 0

    print("init db")
    print("fetch all feeds")

    for source, url in RSS_FEEDS:
        print(f"fetching {source} from {url}")
        try:
            added = fetch_feed(source, url)
        except Exception as exc:
            print(f"[error] failed to fetch {source}: {exc}", file=sys.stderr)
            added = 0

        print(f"added {added} items from {source}")
        total_added += added

    print(f"total added {total_added} items")


if __name__ == "__main__":
    fetch_all_feeds()

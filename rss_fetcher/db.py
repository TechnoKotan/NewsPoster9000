# rss_fetcher/db.py

import json
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict

from .config import DB_PATH


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_session():
    """Context manager for SQLite connection."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create tables if they do not exist."""
    with db_session() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS rss_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                guid TEXT NOT NULL,
                title TEXT,
                link TEXT,
                published TEXT,
                summary TEXT,
                raw_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (source, guid)
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_rss_items_source_published
            ON rss_items (source, published);
            """
        )


def item_exists(conn: sqlite3.Connection, source: str, guid: str) -> bool:
    """Check if item already stored."""
    cur = conn.execute(
        "SELECT 1 FROM rss_items WHERE source = ? AND guid = ? LIMIT 1",
        (source, guid),
    )
    return cur.fetchone() is not None


def insert_item(conn: sqlite3.Connection, item: Dict[str, Any]) -> None:
    """Insert new RSS item into database."""
    conn.execute(
        """
        INSERT OR IGNORE INTO rss_items
        (source, guid, title, link, published, summary, raw_json)
        VALUES (:source, :guid, :title, :link, :published, :summary, :raw_json)
        """,
        {
            "source": item["source"],
            "guid": item["guid"],
            "title": item.get("title"),
            "link": item.get("link"),
            "published": item.get("published"),
            "summary": item.get("summary"),
            "raw_json": json.dumps(item["raw"], ensure_ascii=False),
        },
    )

# rss_fetcher/db.py (добавь в конец файла)

from typing import List


def row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    """Convert SQLite row to plain dict."""
    return {
        "id": row["id"],
        "source": row["source"],
        "guid": row["guid"],
        "title": row["title"],
        "link": row["link"],
        "published": row["published"],
        "summary": row["summary"],
        "raw_json": row["raw_json"],
        "created_at": row["created_at"],
    }


def get_recent_items(
    hours: int = 24,
    limit: int = 100,
    sources: List[str] | None = None,
) -> List[Dict[str, Any]]:
    """
    Get recent RSS items from the last N hours.

    - hours: how far back from now to look
    - limit: max number of items
    - sources: optional list of source names to include
    """
    where_clauses = ["created_at >= datetime('now', ?)"]
    params: List[Any] = [f"-{hours} hours"]

    if sources:
        placeholders = ",".join("?" for _ in sources)
        where_clauses.append(f"source IN ({placeholders})")
        params.extend(sources)

    where_sql = " AND ".join(where_clauses)

    sql = f"""
        SELECT *
        FROM rss_items
        WHERE {where_sql}
        ORDER BY created_at DESC
        LIMIT ?
    """
    params.append(limit)

    with db_session() as conn:
        cur = conn.execute(sql, params)
        rows = cur.fetchall()

    return [row_to_dict(r) for r in rows]

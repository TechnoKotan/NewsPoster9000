# rss_fetcher/db.py

import json
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict
from .utils import normalize_link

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
    """Create tables if they do not exist and apply simple migrations."""
    with db_session() as conn:
        # Основная таблица под RSS, новая схема уже с canonical_link
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS rss_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                guid TEXT NOT NULL,
                title TEXT,
                link TEXT,
                canonical_link TEXT,
                published TEXT,
                summary TEXT,
                raw_json TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (source, guid)
            );
            """
        )

        # Индекс по source, published как и был
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_rss_items_source_published
            ON rss_items (source, published);
            """
        )

        # Легкая миграция для старых баз
        # если таблица уже существовала без canonical_link, добавляем колонку
        cur = conn.execute("PRAGMA table_info(rss_items)")
        cols = {row["name"] for row in cur.fetchall()}
        if "canonical_link" not in cols:
            conn.execute("ALTER TABLE rss_items ADD COLUMN canonical_link TEXT;")

        # Уникальный индекс по канонической ссылке
        # partial index, чтобы не ругался на NULL
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_rss_items_canonical_link
            ON rss_items (canonical_link)
            WHERE canonical_link IS NOT NULL;
            """
        )

        # Таблица под готовые дайджесты
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS digests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                raw_json TEXT
            );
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
    """Insert new RSS item into database, with canonical_link based dedupe."""
    raw_link = item.get("link")
    canonical_link = normalize_link(raw_link)

    conn.execute(
        """
        INSERT OR IGNORE INTO rss_items
        (source, guid, title, link, canonical_link, published, summary, raw_json)
        VALUES (:source, :guid, :title, :link, :canonical_link, :published, :summary, :raw_json)
        """,
        {
            "source": item["source"],
            "guid": item["guid"],
            "title": item.get("title"),
            "link": raw_link,
            "canonical_link": canonical_link,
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
        "canonical_link": row["canonical_link"],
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

# rss_fetcher/db.py

def save_digest(post: Dict[str, Any]) -> None:
    title = (post.get("title") or "").strip()
    body = (post.get("body") or "").strip()
    raw_json = json.dumps(post, ensure_ascii=False)

    if not title and not body:
        return

    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO digests (title, body, raw_json)
            VALUES (?, ?, ?)
            """,
            (title, body, raw_json),
        )


def get_recent_digests(hours: int = 48, limit: int = 10) -> list[Dict[str, Any]]:
    with db_session() as conn:
        cur = conn.execute(
            """
            SELECT *
            FROM digests
            WHERE created_at >= datetime('now', ?)
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (f"-{hours} hours", limit),
        )
        rows = cur.fetchall()

    return [row_to_dict(r) for r in rows]


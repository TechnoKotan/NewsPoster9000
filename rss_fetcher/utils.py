# rss_fetcher/utils.py

from typing import Any, Dict, Optional
from urllib.parse import urlparse, urlunparse, parse_qsl, urlencode

TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "ref",
    "fbclid",
    "gclid",
}


def normalize_link(raw: Optional[str]) -> Optional[str]:
    """
    Нормализуем ссылку для борьбы с дублями.
    * приводим схему и домен к нижнему регистру
    * убираем хвостевой слэш
    * вырезаем типичные трекинг параметры
    """
    if not raw:
        return None

    raw = raw.strip()
    if not raw:
        return None

    parsed = urlparse(raw)

    scheme = parsed.scheme.lower() or "https"
    netloc = parsed.netloc.lower()

    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]

    query_pairs = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=True)
        if k.lower() not in TRACKING_PARAMS
    ]
    query = urlencode(query_pairs, doseq=True)

    return urlunparse((scheme, netloc, path, "", query, ""))


def normalize_entry(entry: Any, source: str) -> Optional[Dict[str, Any]]:
    """
    Приводим RSS item к единому виду.
    * вытаскиваем title, summary, guid
    * если link пустой, а guid похож на ссылку, используем guid как ссылку
    * если и тогда ссылки нет, новость отбрасываем
    """
    title = (entry.get("title") or "").strip()
    summary = (entry.get("summary") or "").strip()

    guid = (entry.get("id") or entry.get("guid") or "").strip()
    link = (entry.get("link") or "").strip()

    # если нет явного link, но guid начинается с http, считаем что это ссылка
    if (not link) and guid and guid.startswith("http"):
        link = guid

    # если и после этого нет ссылки, новость нам не подходит
    if not link:
        print("normalize_entry, drop item because link empty:", title[:120])
        return None

    published = entry.get("published") or entry.get("updated")
    if published:
        published = published.strip()

    return {
        "source": source,
        "guid": guid or link,
        "title": title,
        "summary": summary,
        "link": link,
        "published": published,
        "raw": dict(entry),
    }

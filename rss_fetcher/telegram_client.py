# rss_fetcher/telegram_client.py

from __future__ import annotations

import os
import re
from typing import Any, Dict, List
from html import escape

import requests
from dotenv import load_dotenv

load_dotenv()

URL_PAREN_RE = re.compile(r"\(\s*https?://[^)]+\)")
URL_RE = re.compile(r"https?://\S+")


class TelegramConfigError(RuntimeError):
    pass


def get_telegram_config() -> tuple[str, str]:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token:
        raise TelegramConfigError("TELEGRAM_BOT_TOKEN is not set in .env")
    if not chat_id:
        raise TelegramConfigError("TELEGRAM_CHAT_ID is not set in .env")

    return token, chat_id


def normalize_dashes(text: str) -> str:
    return text.replace("—", "-").replace("–", "-")


def html_escape(text: str) -> str:
    """
    Экранируем текст под HTML parse_mode.
    """
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def inject_inline_links(body: str, links: List[Dict[str, Any]]) -> str:
    """
    Встраиваем ссылки внутрь текста как <a href="...">anchor</a>.

    Алгоритм:
    - проходим по ссылкам с anchor
    - в оригинальном тексте body ищем первое вхождение anchor
    - заменяем его на плейсхолдер
    - после этого экранируем весь текст
    - затем плейсхолдеры заменяем на HTML ссылки
    """
    text = normalize_dashes(body or "")

    placeholders: List[tuple[str, str, str]] = []  # (placeholder, url, anchor)

    for idx, link in enumerate(links):
        url = str(link.get("url") or "").strip()
        anchor = str(link.get("anchor") or "").strip()

        if not url or not anchor:
            continue

        placeholder = f"__LINK_PLACEHOLDER_{idx}__"

        # Пытаемся найти anchor как есть
        pos = text.find(anchor)
        original_anchor = anchor

        if pos == -1:
            # Пробуем регистронезависимый поиск
            lower_text = text.lower()
            lower_anchor = anchor.lower()
            pos = lower_text.find(lower_anchor)
            if pos == -1:
                continue
            original_anchor = text[pos : pos + len(anchor)]

        # Заменяем первое вхождение на плейсхолдер
        text = text[:pos] + placeholder + text[pos + len(original_anchor) :]

        placeholders.append((placeholder, url, original_anchor))

    # Экранируем весь текст
    text_escaped = html_escape(text)

    # Заменяем плейсхолдеры на ссылки
    for placeholder, url, original_anchor in placeholders:
        anchor_escaped = html_escape(original_anchor)
        link_tag = f'<a href="{url}">{anchor_escaped}</a>'
        # placeholder состоит только из букв и подчеркиваний, поэтому html_escape не меняет его
        text_escaped = text_escaped.replace(placeholder, link_tag)

    return text_escaped

def _clean_body_text(body: str) -> str:
    """
    Убираем сырые ссылки, но НЕ трогаем форматирование.
    • вырезаем (https://...)
    • вырезаем голые https ссылки
    • каждая новость с "•" уходит на новую строку
    • НЕ схлопываем пробелы и НЕ ломаем переносы строк
    • перед 'По итогу,' всегда есть пустая строка
    """
    text = body or ""

    # убираем ссылки в скобках
    text = URL_PAREN_RE.sub("", text)

    # убираем голые ссылки
    text = URL_RE.sub("", text)

    # переносим буллеты на новую строку
    text = re.sub(r"[ \t]*•[ \t]*", r"\n• ", text)

    # очищаем концы строк, но не убиваем внутренние пустые строки
    text = "\n".join(line.rstrip() for line in text.splitlines())

    # гарантируем пустую строку перед 'По итогу,'
    # если сейчас текст выглядит как '\nПо итогу,', превращаем в '\n\nПо итогу,'
    text = re.sub(r"(?<!\n)\nПо итогу,", "\n\nПо итогу,", text)

    return text.strip()




def build_telegram_message_html(
    title: Optional[str],
    body: Optional[str],
    links: Optional[List[Any]] = None,
) -> str:
    """
    Жесткий режим:
    • в теле не остается сырых URL, только нормальный текст
    • используем только инлайн ссылки по anchor
    • если anchor не найден в тексте, эту ссылку игнорируем
    • никаких блоков "Источники" и голых ссылок внизу
    """
    title = (title or "").strip()
    raw_body = (body or "").strip()

    # Чистим текст от сырых ссылок
    body_text = _clean_body_text(raw_body)

    # Экранируем для HTML
    escaped_body = escape(body_text)
    escaped_title = escape(title)

    html_body = escaped_body

    if not links:
        if title:
            return f"<b>{escaped_title}</b>\n\n{html_body}"
        return html_body

    # Собираем только валидные анкеры
    inline_links: List[Dict[str, str]] = []
    lower_body = body_text.lower()

    for item in links or []:
        if not isinstance(item, dict):
            continue

        url = str(item.get("url") or "").strip()
        anchor = str(item.get("anchor") or "").strip()

        if not url or not anchor:
            print("drop link, no url or anchor:", item)
            continue

        if anchor.lower() not in lower_body:
            print("drop link, anchor not found in body:", item)
            continue

        inline_links.append({"url": url, "anchor": anchor})

    # Вставляем инлайн ссылки
    for link in inline_links:
        url = escape(link["url"])
        anchor = link["anchor"]

        # Ищем escaped anchor внутри escaped_body
        escaped_anchor = escape(anchor)
        html_body = html_body.replace(
            escaped_anchor,
            f'<a href="{url}">{escaped_anchor}</a>',
        )

    if title:
        return f"<b>{escaped_title}</b>\n\n{html_body}"

    return html_body



def send_telegram_message(text_html: str) -> Dict[str, Any]:
    """
    Отправка HTML сообщения в Telegram канал.
    """
    token, chat_id = get_telegram_config()

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    payload = {
        "chat_id": chat_id,
        "text": text_html,
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }

    print("")
    print("=== TELEGRAM SEND DEBUG ===")
    print("Telegram API URL:", url)
    print("Telegram payload dict:")
    print(payload)

    resp = requests.post(url, json=payload, timeout=10)

    print("Telegram HTTP status:", resp.status_code)
    try:
        print("Telegram raw response text:")
        print(resp.text)
    except Exception:
        pass

    if not resp.ok:
        raise RuntimeError(
            f"Telegram API error: {resp.status_code} {resp.text}"
        )

    try:
        data = resp.json()
    except Exception:
        print("Failed to decode Telegram JSON, raw text:")
        print(resp.text)
        raise

    print("Telegram JSON decoded ok.")
    return data


def send_post_to_telegram(post: Dict[str, Any]) -> Dict[str, Any]:
    """
    Принимает post из llm_client.generate_digest и отправляет его в телеграм.
    """
    title = (post.get("title") or "").strip()
    body = (post.get("body") or "").strip()
    links = post.get("links") or []

    print("")
    print("=== TELEGRAM POST DEBUG ===")
    print("Post title:", title)
    print("Post body length:", len(body))
    print("Post links:", links)

    text_html = build_telegram_message_html(title=title, body=body, links=links)

    print("")
    print("=== TELEGRAM HTML MESSAGE ===")
    print(text_html)

    if not text_html:
        raise RuntimeError("Empty telegram message after formatting.")

    return send_telegram_message(text_html)



def send_post_to_telegram(post: Dict[str, Any]) -> Dict[str, Any]:
    """
    Принимает post из llm_client.generate_digest и отправляет его в телеграм.
    """
    title = (post.get("title") or "").strip()
    body = (post.get("body") or "").strip()
    links = post.get("links") or []

    text_html = build_telegram_message_html(title=title, body=body, links=links)

    if not text_html:
        raise RuntimeError("Empty telegram message after formatting.")

    return send_telegram_message(text_html)

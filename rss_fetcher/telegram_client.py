# rss_fetcher/telegram_client.py

from __future__ import annotations

import os
from typing import Any, Dict, List

import requests
from dotenv import load_dotenv

load_dotenv()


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


def build_telegram_message_html(title: str, body: str, links: List[Any]) -> str:
    """
    Собираем финальный HTML текст для Telegram.

    Если links содержит объекты с {"url", "anchor"}, встраиваем ссылки в body.
    Если anchors нет, падаем обратно на старый режим с блоком "Источники".
    """
    title = normalize_dashes((title or "").strip())
    body = (body or "").strip()

    # Проверяем, есть ли хотя бы одна ссылка с anchor
    rich_links: List[Dict[str, Any]] = []
    simple_urls: List[str] = []

    for item in links or []:
        if isinstance(item, dict) and "url" in item and "anchor" in item:
            rich_links.append(item)
        else:
            # на всякий случай поддержим старый формат ссылок как строк
            if isinstance(item, str):
                simple_urls.append(item)

    parts: List[str] = []

    # Заголовок
    if title:
        title_html = html_escape(title)
        parts.append(f"🔥 <b>{title_html}</b>")
        parts.append("")

    # Тело
    if rich_links:
        body_html = inject_inline_links(body, rich_links)
        parts.append(body_html)
    else:
        # Старый режим: просто экранируем body
        body_html = html_escape(normalize_dashes(body))
        parts.append(body_html)

    # Если anchors есть, блок "Источники" можно не показывать, текст и так кликается
    # Но если anchors нет совсем, добавим хотя бы простой список ссылок
    if not rich_links and simple_urls:
        parts.append("")
        parts.append("<b>Источники:</b>")
        for url in simple_urls:
            url = url.strip()
            if url:
                # простая кликабельная ссылка
                parts.append(f'<a href="{url}">{html_escape(url)}</a>')

    message_html = "\n".join(parts).strip()
    message_html = normalize_dashes(message_html)

    return message_html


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

    resp = requests.post(url, json=payload, timeout=10)

    if not resp.ok:
        raise RuntimeError(
            f"Telegram API error: {resp.status_code} {resp.text}"
        )

    return resp.json()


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

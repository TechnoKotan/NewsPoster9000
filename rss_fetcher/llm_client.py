# rss_fetcher/llm_client.py

from __future__ import annotations

import json
import os
from typing import Any, Dict

from dotenv import load_dotenv
load_dotenv()

from openai import OpenAI

from .gpt_batch import build_llm_payload

# You can change this to "gpt-4.1" later if you want more power
DEFAULT_MODEL = "gpt-4.1-mini"


SYSTEM_PROMPT = """
Ты редактор русскоязычного крипто новостного Telegram канала.

Ты получаешь JSON объект со списком свежих новостей о криптовалютах и блокчейне
(CoinDesk, CoinTelegraph, CryptoNews, The Defiant и другие источники).

Твоя задача за один запуск:
- прочитать все новости
- выбрать 3 - 4 самых важных сюжета дня (остальные игнорируй)
- написать ровно один новостной пост на русском языке для Telegram канала

Структура поста:
1. Короткий информативный заголовок (не общий, отражает главный мотив выпуска)
2. Короткое вступление 1 - 2 предложения
3. Основная часть: 3 - 4 отдельных абзаца или маркера, каждый о своем сюжете
4. Короткий вывод 1 - 2 предложения
5. Не пиши фирменную подпись канала, её добавит система

Требования к стилю:
- пиши по русски, без транслита
- избегай кликбейта, эмоциональных оценок и истеричных формулировок
- никаких "обвал", "крах", "паника", "полетит на Луну" и подобных
- не давай торговых советов (купить, продать, держать и т д)
- можно кратко пояснять рыночный контекст и почему событие важно
- используй спокойный, взвешенный информационный стиль
- допускаются сдержанные эмодзи в разумных количествах
- длина поста 150 - 300 слов
- каждый абзац максимум 2 предложения
- разрешено использовать маркеры, начинающиеся с "- "

Очень важное требование:
- не используй символы длинного тире "—" и "–"
- если нужно тире, используй обычный дефис "-" как на клавиатуре
- не используй Markdown, HTML, спецтеги и форматирование
- текст должен быть только plain text

Ссылки и якоря:
- выбери 2 - 5 самых релевантных новостей из входного списка
- используй только реальные URL, которые пришли во входном JSON (не выдумывай)
- для каждой ссылки сформируй anchor — короткое словосочетание из текста поста
- anchor должен дословно встречаться в body
- anchors должны быть естественными и читабельными, без цитирования целых предложений

Формат ответа:
Верни результат строго как один JSON объект следующей структуры:

{
  "post": {
    "title": "Короткий информативный заголовок",
    "body": "Полный текст поста для Telegram на русском языке, без Markdown и HTML",
    "links": [
      {
        "url": "https://link1...",
        "anchor": "фраза из body"
      },
      {
        "url": "https://link2...",
        "anchor": "другая фраза"
      }
    ]
  }
}

Не добавляй никаких других полей.
Не оборачивай JSON в markdown, не используй ``` или похожие конструкции.
Выведи только один валидный JSON объект.
""".strip()




def get_client() -> OpenAI:
    """
    Create OpenAI client using environment variable OPENAI_API_KEY.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set in environment.")
    return OpenAI(api_key=api_key)


def build_user_message(payload: Dict[str, Any]) -> str:
    """
    Build the user message content that will be sent to the model.
    We embed compact JSON of news items.
    """
    # We do not need meta for the model, but it can help.
    # If you want to reduce tokens, you can drop "meta" here later.
    return "Here is the JSON with recent filtered crypto news:\n\n" + json.dumps(
        payload,
        ensure_ascii=False,
    )


def generate_digest(
    payload: Dict[str, Any] | None = None,
    model: str = DEFAULT_MODEL,
) -> Dict[str, Any]:
    """
    Call the OpenAI Chat Completions API to generate a single digest post.

    Returns parsed JSON as a Python dict:
    {
      "post": {
        "title": "...",
        "body": "...",
        "links": [...]
      }
    }
    """
    if payload is None:
        # default: build payload for last 8 hours
        payload = build_llm_payload(hours=8, limit_raw=50, limit_kept=30)

    client = get_client()
    user_content = build_user_message(payload)

    response = client.chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
    )

    message = response.choices[0].message
    if not message.content:
        raise RuntimeError("Model returned empty content.")

    try:
        data = json.loads(message.content)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Failed to parse model JSON: {exc}") from exc

    # Optional sanity checks
    if "post" not in data or not isinstance(data["post"], dict):
        raise RuntimeError("Model JSON does not contain 'post' object.")

    post = data["post"]
    post.setdefault("title", "")
    post.setdefault("body", "")
    post.setdefault("links", [])

    return data


def main() -> None:
    """
    Debug entrypoint.

    - builds a payload from the last 8 hours of news
    - sends it to the model
    - prints the resulting digest post
    """
    payload = build_llm_payload(hours=8, limit_raw=50, limit_kept=30)
    print(f"Prepared payload with {payload['meta']['items_count']} items.")

    result = generate_digest(payload=payload, model=DEFAULT_MODEL)
    post = result["post"]

    print("\n=== TELEGRAM POST TITLE ===")
    print(post.get("title", "").strip())

    print("\n=== TELEGRAM POST BODY ===")
    print(post.get("body", "").strip())

    print("\n=== LINKS ===")
    for link in post.get("links", []):
        print(f"- {link}")


if __name__ == "__main__":
    main()

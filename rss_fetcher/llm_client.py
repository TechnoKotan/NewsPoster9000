# rss_fetcher/llm_client.py

from __future__ import annotations
import re

import json
import os
from typing import Any, Dict, List

from dotenv import load_dotenv
load_dotenv()

from openai import OpenAI

from .gpt_batch import build_llm_payload

# You can change this to "gpt-4.1" later if you want more power
DEFAULT_MODEL = "gpt-4.1"


SYSTEM_PROMPT = """
Ты редактор живого русскоязычного крипто новостного Telegram канала с узнаваемым характером.

Ты получаешь JSON объект payload со следующими полями:
• meta, служебная информация
• items, список свежих отфильтрованных новостей о криптовалютах и блокчейне
• previous_digests, несколько предыдущих выпусков канала за последние два дня

Твоя задача за один запуск:
• прочитать items и previous_digests
• выбрать от трех до четырех самых важных сюжетов дня, остальные игнорируй
• вернуть структурированный объект с заголовком, введением, списком сюжетов, выводом и ссылками

Тон и стиль:
• пиши как автор живой крипто телеги, а не как официальный пресс релиз
• допускается легкая ирония и разговорные формулировки, но без мата и оскорблений
• избегай штампов вроде "по мнению экспертов", "актуальная повестка", "данная статья рассматривает"
• давай максимум конкретики, цифр и действий, минимум воды
• каждый сюжет держится на одном ярком факте, цифре или конфликте, лишние детали можно выкинуть
• вывод должен быть емким и аналитическим, без пространных общих фраз, типа, "это событие важно для рынка", "следите за тенденциями" и т д, прямо жесткая аналитика. 

Структура содержимого:
Ты не пишешь готовый длинный текст. Вместо этого ты заполняешь поля:

• title, короткий информативный заголовок без точки в конце
• intro, массив из одного двух коротких предложений, которые объясняют, зачем читателю этот выпуск
• stories, массив из трех четырех элементов, каждый элемент это один сюжет дня, в одном двух предложениях с конкретикой и последствиями
• outro, массив из одного двух предложений общего вывода, что все эти события вместе означают для рынка и обычного холдера
• links, массив ссылок на самые важные сюжеты
Каждый элемент массива stories должен быть самодостаточным абзацем без символов переноса строк внутри.  
Когда мы будем собирать текст, каждая история будет начинаться с новой строки с символа "•".  
Поэтому не начинай историю с "•", просто напиши текст. Символы буллета будут добавлены системой.

Повторы и previous_digests:
• массив previous_digests содержит несколько предыдущих выпусков канала за последние два дня
• если новая заметка по смыслу повторяет то, о чем уже писали в этих выпусках, и в ней нет новых фактов или цифр, не включай ее в stories
• если история получила развитие, появились новые факты, даты или значения, можно включить ее в stories, но обязательно коротко подчеркни, что именно изменилось по сравнению с прошлым выпуском

Ссылки и anchors:
• для самых важных сюжетов (обычно от двух до четырех) заполни массив links
• каждый элемент массива links должен иметь вид:
  { "url": "https://пример", "anchor": "фраза из текста" }
• используй только реальные URL из items, не придумывай новые
• поле url обязательно, это строка с полным адресом новости
• поле anchor это короткая фраза из двух шести слов
• фраза anchor обязана дословно встречаться хотя бы в одном элементе массива intro, stories или outro, без изменения порядка слов
• не вставляй URL в сами тексты intro, stories и outro, ссылки существуют только в массиве links

Технические ограничения для текста:
• язык только русский
• не используй эмодзи
• не используй Markdown, HTML, спецтеги или форматирование внутри строк
• не вставляй голые URL вида "https://..." в строки intro, stories или outro

Формат ответа:
Верни один JSON объект строго следующей структуры:

{
  "post": {
    "title": "Короткий информативный заголовок без точки в конце",
    "intro": [
      "одно короткое предложение введения",
      "опционально второе предложение введения"
    ],
    "stories": [
      "сюжет номер один, два - три предложения",
      "сюжет номер два",
      "сюжет номер три"
    ],
    "outro": [
      "одно предложение вывода",
      "опционально второе предложение вывода"
    ],
    "links": [
      {
        "url": "https://link1...",
        "anchor": "фраза из текста"
      },
      {
        "url": "https://link2...",
        "anchor": "другая фраза из текста"
      }
    ]
  }
}

Не добавляй никаких других полей.
Не оборачивай JSON в Markdown, не используй тройные кавычки.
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




def normalize_dashes(text: str) -> str:
    """
    Нормализует тире в тексте.
    Длинное тире (— U+2014) и среднее тире (– U+2013),
    а также несколько похожих символов, заменяются на обычный ASCII дефис "-".
    Обычные дефисы остаются как есть.
    """
    if not text:
        return text

    return (
        text.replace("\u2014", "-")   # длинное тире —
            .replace("\u2013", "-")   # среднее тире –
            .replace("\u2012", "-")   # figure dash
            .replace("\u2010", "-")   # hyphen
            .replace("\u2212", "-")   # minus sign
    )

    import re

def normalize_hyphens_with_spaces(text: str) -> str:
    """
    Превращает конструкции вида 'слово-слово' в 'слово - слово'.
    Работает только с обычным ASCII дефисом '-'.
    Если пробелы уже есть, ничего не меняет.
    """
    if not text:
        return text

    # Шаблон: нет пробела перед дефисом и нет пробела после
    # Пример совпадений: OG-холдеров, биткоин-сокровищницы, 2-3
    pattern = r"(?<!\s)-(?=\S)"

    # Функция замены: вставляем пробел с двух сторон, но только если вокруг нет пробелов
    def replacer(match):
        return " - "

    # Сначала заменяем дефис без пробелов справа или слева
    text = re.sub(pattern, replacer, text)

    # Удаляем возможный двойной пробел, если текст был очищен ранее
    text = re.sub(r"\s{2,}", " ", text)

    # Если случайно получилось " -  слово", поправим пробелы
    text = re.sub(r"\s+-\s+", " - ", text)

    return text



def assemble_post_body(
    intro: List[str] | None,
    stories: List[str] | None,
    outro: List[str] | None,
    summary_marker: str = "По итогу,"
) -> str:
    """
    Собираем финальный текст поста с нормальным форматированием.

    Формат:
    интро одним абзацем

    • сюжет 1
    • сюжет 2
    • сюжет 3

    По итогу,
    дальше вывод одним абзацем
    """
    intro = intro or []
    stories = stories or []
    outro = outro or []

    lines: List[str] = []

    # Интро
    intro_sentences = [s.strip() for s in intro if s and s.strip()]
    if intro_sentences:
        lines.append(" ".join(intro_sentences))
        lines.append("")  # пустая строка перед сюжетами

    # Сюжеты
    for raw_story in stories:
        story = (raw_story or "").strip()
        if not story:
            continue
        lines.append(f"• {story}")

    # Вывод
    outro_sentences = [s.strip() for s in outro if s and s.strip()]
    if outro_sentences:
        if lines:
            lines.append("")  # пустая строка перед выводом

        lines.append(summary_marker)

        outro_text = " ".join(outro_sentences).strip()
        if outro_text:
            # первая буква выводного абзаца принудительно с маленькой
            first = outro_text[0].lower()
            outro_text = first + outro_text[1:]
            lines.append(outro_text)

    body = "\n".join(lines).strip()
    # на всякий случай нормализуем тире и тут
    body = normalize_dashes(body)
    body = normalize_hyphens_with_spaces(body)
    return body






def generate_digest(
    payload: Dict[str, Any] | None = None,
    model: str = DEFAULT_MODEL,
) -> Dict[str, Any]:
    """
    Вызов OpenAI Chat Completions API чтобы получить один дайджест пост.

    Возвращает dict вида:
    {
      "post": {
        "title": "...",
        "body": "...",
        "links": [...]
      }
    }
    """
    if payload is None:
        print("No payload passed into generate_digest, building default payload...")
        payload = build_llm_payload(hours=8, limit_raw=50, limit_kept=30)
    else:
        print("generate_digest got payload from caller")

    meta = payload.get("meta", {})
    items = payload.get("items", [])

    print("generate_digest, payload meta:", meta)
    print(f"generate_digest, items_count from meta: {meta.get('items_count')}")
    print(f"generate_digest, items list length: {len(items)}")

    client = get_client()
    user_content = build_user_message(payload)

    print("")
    print("=== USER MESSAGE FOR MODEL, preview ===")
    preview_len = 2000
    print(user_content[:preview_len])
    print("")
    print("User message total length:", len(user_content))

    response = client.chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
    )

    usage = getattr(response, "usage", None)
    if usage is not None:
        print("LLM token usage info:", usage)

    message = response.choices[0].message
    if not message.content:
        raise RuntimeError("Model returned empty content.")

    print("")
    print("=== RAW LLM MESSAGE CONTENT ===")
    print(message.content)

    try:
        data = json.loads(message.content)
    except json.JSONDecodeError as exc:
        print("Failed to parse model JSON, raw content was:")
        print(message.content)
        raise RuntimeError(f"Failed to parse model JSON: {exc}") from exc

    print("Parsed LLM JSON, top level keys:", list(data.keys()))

    post = data["post"]

    title = (post.get("title") or "").strip()
    intro = post.get("intro") or []
    stories = post.get("stories") or []
    outro = post.get("outro") or []
    links = post.get("links") or []

    body_text = assemble_post_body(
        intro=intro,
        stories=stories,
        outro=outro,
    )

    # нормализуем тире в заголовке
    title = normalize_dashes(title)
    title = normalize_hyphens_with_spaces(title)

    post["title"] = title
    post["body"] = body_text
    post["links"] = links

    data["post"] = post

    print("")
    print("Digest from model, debug:")
    print("Title:", title)
    print("Body length:", len(body_text))
    print("Body preview:")
    print(body_text[:400])
    print("Links:", links)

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

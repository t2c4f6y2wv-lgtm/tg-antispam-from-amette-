import os
from openai import AsyncOpenAI

API_KEY = os.environ.get("AI_API_KEY", "")
BASE_URL = os.environ.get("AI_BASE_URL", "https://openrouter.ai/api/v1")
MODEL = os.environ.get("AI_MODEL", "meta-llama/llama-3.1-8b-instruct:free")

_client = None


def _get_client():
    global _client
    if _client is None:
        if not API_KEY:
            return None
        _client = AsyncOpenAI(api_key=API_KEY, base_url=BASE_URL)
    return _client


SYSTEM_PROMPT = (
    "Ты — помощник Telegram-бота антиспама в канале. Отвечай коротко и по делу. "
    "На вопросы про мут в канале отвечай: технически мута в канале нет, "
    "бот удаляет частые сообщения админов при спаме (больше 6 за 30 секунд), "
    "а владелец может снять заморозку командой /stop @username. "
    "Если спрашивают про настройки — подсказывай по возможностям бота."
)


async def ask_ai(user_text: str) -> str:
    client = _get_client()
    if client is None:
        return "AI не настроен: добавь переменную AI_API_KEY в Railway Variables."
    try:
        resp = await client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_text},
            ],
            max_tokens=300,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"Ошибка AI: {e}"

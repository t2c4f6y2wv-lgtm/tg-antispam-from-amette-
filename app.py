import asyncio
import os
import time
from collections import defaultdict

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message

from ai_chat import ask_ai

TOKEN = os.environ["TOKEN"]
OWNER_ID = int(os.environ["OWNER_ID"])

FLOOD_LIMIT = 6          # больше 6 = спам
FLOOD_WINDOW = 30        # за 30 секунд
WATCH_ADMINS = set()     # пусто = все админы

MUTED_USERNAMES = set()
MUTED_IDS = set()

bot = Bot(TOKEN)
dp = Dispatcher()
posts = defaultdict(list)


def _is_muted(user) -> bool:
    if user is None:
        return False
    if user.id in MUTED_IDS:
        return True
    if user.username and user.username.lower() in MUTED_USERNAMES:
        return True
    return False


@dp.channel_post()
async def anti_spam(msg: Message):
    user = msg.from_user
    if user is None:
        return
    if WATCH_ADMINS and user.id not in WATCH_ADMINS:
        return
    if user.id == OWNER_ID:
        return

    if _is_muted(user):
        try:
            await bot.delete_message(msg.chat.id, msg.message_id)
        except Exception:
            pass
        return

    now = time.time()
    posts[user.id] = [(t, mid) for t, mid in posts[user.id] if now - t < FLOOD_WINDOW]
    posts[user.id].append((now, msg.message_id))

    if len(posts[user.id]) > FLOOD_LIMIT:
        for _, mid in posts[user.id]:
            try:
                await bot.delete_message(msg.chat.id, mid)
            except Exception:
                pass
        posts[user.id].clear()

        if user.username:
            MUTED_USERNAMES.add(user.username.lower())
        MUTED_IDS.add(user.id)

        try:
            await bot.send_message(
                OWNER_ID,
                f"⚠️ Админ {user.full_name} (@{user.username or 'без_юзернейма'}, id {user.id}) "
                f"начал спамить в «{msg.chat.title}».\n"
                f"Все его дальнейшие сообщения будут удаляться.\n"
                f"Чтобы снять заморозку: /stop @{user.username or user.id}"
            )
        except Exception:
            pass


def _parse_target(text: str):
    parts = (text or "").split(maxsplit=1)
    if len(parts) < 2:
        return None, None
    t = parts[1].strip()
    if t.startswith("@"):
        return "username", t[1:].lower()
    if t.isdigit():
        return "id", int(t)
    return "username", t.lower()


@dp.message(Command("stop"))
async def cmd_stop(msg: Message):
    if msg.from_user.id != OWNER_ID:
        return
    kind, val = _parse_target(msg.text)
    if not val:
        await msg.answer("Формат: /stop @username или /stop 123456789")
        return
    if kind == "username":
        MUTED_USERNAMES.discard(val)
        await msg.answer(f"✅ @{val} разморожен, может писать свободно.")
    else:
        MUTED_IDS.discard(val)
        await msg.answer(f"✅ id {val} разморожен, может писать свободно.")


@dp.message(Command("list"))
async def cmd_list(msg: Message):
    if msg.from_user.id != OWNER_ID:
        return
    await msg.answer(
        "Заморожены (@username): "
        + (", ".join("@" + u for u in MUTED_USERNAMES) or "—")
        + "\nЗаморожены (id): "
        + (", ".join(str(i) for i in MUTED_IDS) or "—")
    )


# === AI в личке бота ===
@dp.message(lambda m: m.chat.type == "private")
async def private_chat(msg: Message):
    text = (msg.text or "").strip()
    if not text:
        return
    if text.startswith("/"):
        return
    await bot.send_chat_action(msg.chat.id, "typing")
    answer = await ask_ai(text)
    await msg.answer(answer)


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

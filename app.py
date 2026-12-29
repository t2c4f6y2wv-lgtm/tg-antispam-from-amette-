import asyncio
import os
import time
from collections import defaultdict

from aiogram import Bot, Dispatcher
from aiogram.types import Message

TOKEN = os.environ["TOKEN"]
OWNER_ID = int(os.environ["OWNER_ID"])

FLOOD_LIMIT = 3
FLOOD_WINDOW = 30
WATCH_ADMINS = set()

bot = Bot(TOKEN)
dp = Dispatcher()
posts = defaultdict(list)

@dp.channel_post()
async def anti_spam(msg: Message):
    user = msg.from_user
    if user is None:
        return
    if WATCH_ADMINS and user.id not in WATCH_ADMINS:
        return
    if user.id == OWNER_ID:
        return

    now = time.time()
    posts[user.id] = [t for t in posts[user.id] if now - t < FLOOD_WINDOW]
    posts[user.id].append(now)

    if len(posts[user.id]) > FLOOD_LIMIT:
        try:
            await bot.delete_message(msg.chat.id, msg.message_id)
            await bot.send_message(
                OWNER_ID,
                f"⚠️ Удалён пост от {user.full_name} (id {user.id}) в «{msg.chat.title}» — флуд."
            )
        except Exception as e:
            await bot.send_message(OWNER_ID, f"Ошибка: {e}")
        posts[user.id].clear()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

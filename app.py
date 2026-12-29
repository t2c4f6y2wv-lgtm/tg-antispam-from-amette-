import asyncio
import os
import time
from collections import defaultdict

from aiogram import Bot, Dispatcher
from aiogram.types import Message

TOKEN = os.environ["TOKEN"]
OWNER_ID = int(os.environ["OWNER_ID"])

FLOOD_LIMIT = 6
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
    posts[user.id] = [(t, mid) for t, mid in posts[user.id] if now - t < FLOOD_WINDOW]
    posts[user.id].append((now, msg.message_id))

    if len(posts[user.id]) > FLOOD_LIMIT:
        for _, mid in posts[user.id]:
            try:
                await bot.delete_message(msg.chat.id, mid)
            except Exception:
                pass
        posts[user.id].clear()
        try:
            await bot.send_message(
                OWNER_ID,
                f"⚠️ Удалены все сообщения от {user.full_name} (id {user.id}) в «{msg.chat.title}» — флуд."
            )
        except Exception:
            pass

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

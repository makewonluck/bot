# bot.py — polling mode (no webhook needed)
import asyncio
import logging

from aiogram import Bot, Dispatcher

from config import BOT_TOKEN, PLANS
from db.database import init_db
from handlers.handlers import router

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
dp.include_router(router)


async def main():
    init_db()
    await bot.delete_webhook(drop_pending_updates=True)
    log.info("Bot started (polling)")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

# bot.py — точка входа, webhook сервер
import asyncio
import json
import logging
from aiohttp import web

from aiogram import Bot, Dispatcher
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

from config import (
    BOT_TOKEN, WEBHOOK_URL, CRYPTOBOT_WEBHOOK_PATH,
    PLANS
)
from db.database import init_db, get_invoice, mark_invoice_paid, create_subscription, upsert_user
from handlers.handlers import router
from services.cryptobot import verify_webhook
from services.vpn import xui

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
dp.include_router(router)


# ── Вебхук от CryptoBot (оплата подтверждена) ────────────
async def cryptobot_webhook(request: web.Request) -> web.Response:
    body = await request.read()
    sig = request.headers.get("Crypto-Pay-Api-Signature", "")

    if not verify_webhook(body, sig):
        log.warning("CryptoBot webhook: invalid signature")
        return web.Response(status=403)

    data = json.loads(body)
    log.info(f"CryptoBot event: {data.get('update_type')}")

    if data.get("update_type") != "invoice_paid":
        return web.Response(status=200)

    invoice_data = data["payload"]
    cryptobot_id = str(invoice_data["invoice_id"])
    invoice = get_invoice(cryptobot_id)

    if not invoice or invoice["status"] == "paid":
        return web.Response(status=200)

    # Парсим payload который мы положили при создании инвойса
    payload = json.loads(invoice_data.get("payload", "{}"))
    user_id = payload.get("user_id") or invoice["user_id"]
    plan_key = payload.get("plan") or invoice["plan_key"]
    plan = PLANS[plan_key]

    try:
        # Создаём клиента на VPN сервере
        vpn_data = await xui.add_client(days=plan["days"], label=str(user_id))

        # Сохраняем подписку в БД
        mark_invoice_paid(cryptobot_id)
        create_subscription(
            user_id=user_id,
            plan_key=plan_key,
            days=plan["days"],
            vpn_uuid=vpn_data["uuid"],
            vpn_key=vpn_data["vless_key"],
        )

        # Отправляем ключ пользователю
        await bot.send_message(
            user_id,
            f"Оплата получена!\n\n"
            f"Тариф: {plan['name']}\n\n"
            f"Твой ключ:\n<code>{vpn_data['vless_key']}</code>\n\n"
            f"Вставь в Hiddify или v2rayNG.\n"
            f"Инструкция: /help",
            parse_mode="HTML"
        )
        log.info(f"Subscription activated for user {user_id}, plan {plan_key}")

    except Exception as e:
        log.error(f"Failed to activate for user {user_id}: {e}")
        await bot.send_message(
            user_id,
            "Оплата получена, но возникла техническая проблема. "
            "Свяжитесь с поддержкой — всё решим быстро."
        )

    return web.Response(status=200)


# ── Запуск ────────────────────────────────────────────────
async def on_startup(app: web.Application):
    init_db()
    await bot.set_webhook(
        url=f"{WEBHOOK_URL}/telegram",
        allowed_updates=["message", "callback_query"]
    )
    log.info("Bot started")


async def on_shutdown(app: web.Application):
    await bot.delete_webhook()
    await bot.session.close()


def main():
    app = web.Application()
    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)

    # Webhook от Telegram
    SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/telegram")

    # Webhook от CryptoBot
    app.router.add_post(CRYPTOBOT_WEBHOOK_PATH, cryptobot_webhook)

    setup_application(app, dp, bot=bot)
    web.run_app(app, host="0.0.0.0", port=8080)


if __name__ == "__main__":
    main()

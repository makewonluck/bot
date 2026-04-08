# handlers/handlers.py
import uuid
import random
import string
from datetime import datetime

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart, Command

from config import PLANS, SBP_PHONE, SBP_BANK, SBP_NAME
# from db.database import (
#     upsert_user, create_invoice, get_active_subscription,
#     mark_invoice_paid, create_subscription, get_invoice
# )
# from services.cryptobot import create_invoice as cb_create_invoice

router = Router()

WELCOME_TEXT = (
    "👋 Добро пожаловать в <b>Happ</b>!\n\n"
    "📡 Сервис обеспечивает стабильный и быстрый доступ "
    "к контенту по всему миру.\n\n"
    "✅ Что входит в подписку:\n"
    "  • Неограниченный трафик\n"
    "  • Работает на всех устройствах\n"
    "  • Поддержка 24/7\n\n"
    "Выбери действие ниже 👇"
)


def main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Оформить подписку", callback_data="plans")],
        [InlineKeyboardButton(text="👤 Мой аккаунт",       callback_data="account")],
        [InlineKeyboardButton(text="📖 Инструкция",        callback_data="instructions")],
    ])


def generate_access_key() -> str:
    """Генерирует случайный код доступа в формате XXXX-XXXX-XXXX-XXXX."""
    segments = [
        ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
        for _ in range(4)
    ]
    return '-'.join(segments)


# ── /start ────────────────────────────────────────────────
@router.message(CommandStart())
async def cmd_start(msg: Message):
    # upsert_user(msg.from_user.id, msg.from_user.username or "", msg.from_user.first_name or "")
    await msg.answer(WELCOME_TEXT, reply_markup=main_keyboard(), parse_mode="HTML")


# ── Список тарифов ────────────────────────────────────────
@router.callback_query(F.data == "plans")
async def show_plans(cb: CallbackQuery):
    buttons = []
    for key, plan in PLANS.items():
        label = f"{plan['name']} — {plan['rub']} ₽"
        buttons.append([InlineKeyboardButton(text=label, callback_data=f"buy:{key}")])
    buttons.append([InlineKeyboardButton(text="← Назад", callback_data="back_start")])

    await cb.message.edit_text(
        "💳 <b>Выбери тариф:</b>\n\n"
        f"  1 месяц  — {PLANS['1m']['rub']} ₽\n"
        f"  3 месяца — {PLANS['3m']['rub']} ₽  <i>(скидка)</i>\n"
        f"  1 год    — {PLANS['1y']['rub']} ₽  <i>(выгоднее всего)</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await cb.answer()


# ── Выбор способа оплаты ──────────────────────────────────
@router.callback_query(F.data.startswith("buy:"))
async def buy_plan(cb: CallbackQuery):
    plan_key = cb.data.split(":")[1]
    plan = PLANS[plan_key]

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=f"🏦 Оплатить {plan['rub']} ₽ через СБП",
            callback_data=f"pay_sbp:{plan_key}"
        )],
        [InlineKeyboardButton(text="← Назад к тарифам", callback_data="plans")],
    ])

    await cb.message.edit_text(
        f"📋 <b>{plan['name']}</b>\n\n"
        f"Сумма: <b>{plan['rub']} ₽</b>\n\n"
        f"Выбери способ оплаты:",
        reply_markup=kb,
        parse_mode="HTML"
    )
    await cb.answer()


# ── Оплата через СБП ──────────────────────────────────────
@router.callback_query(F.data.startswith("pay_sbp:"))
async def pay_sbp(cb: CallbackQuery):
    plan_key = cb.data.split(":")[1]
    plan = PLANS[plan_key]
    user_id = cb.from_user.id

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Я оплатил — получить код доступа",
                              callback_data="sbp_confirm")],
        [InlineKeyboardButton(text="← Назад", callback_data=f"buy:{plan_key}")],
    ])

    await cb.message.edit_text(
        f"🏦 <b>Оплата через СБП</b>\n\n"
        f"Тариф: <b>{plan['name']}</b>\n"
        f"Сумма: <b>{plan['rub']} ₽</b>\n\n"
        f"📲 Переведи по СБП:\n"
        f"  Телефон: <code>{SBP_PHONE}</code>\n"
        f"  Банк: {SBP_BANK}\n"
        f"  Получатель: {SBP_NAME}\n\n"
        f"💬 В комментарии укажи свой ID: <code>{user_id}</code>\n\n"
        f"После оплаты нажми кнопку ниже 👇",
        reply_markup=kb,
        parse_mode="HTML"
    )
    await cb.answer()


# ── Подтверждение СБП — высылаем код доступа ─────────────
@router.callback_query(F.data == "sbp_confirm")
async def sbp_confirm(cb: CallbackQuery):
    access_key = generate_access_key()

    await cb.message.answer(
        f"✅ <b>Подписка активирована!</b>\n\n"
        f"🔑 <b>Твой код доступа:</b>\n"
        f"<code>{access_key}</code>\n\n"
        f"Скопируй код и введи его в приложении Happ.\n"
        f"Инструкция: /happ",
        parse_mode="HTML"
    )
    await cb.answer("Код отправлен!")


# ── Аккаунт ───────────────────────────────────────────────
@router.callback_query(F.data == "account")
async def show_account(cb: CallbackQuery):
    sub = None  # get_active_subscription(cb.from_user.id)
    if not sub:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Оформить подписку", callback_data="plans")]
        ])
        await cb.message.edit_text("У тебя нет активной подписки.", reply_markup=kb)
        await cb.answer()
        return

    expires = sub["expires_at"]
    if isinstance(expires, str):
        expires = datetime.fromisoformat(expires)
    days_left = (expires - datetime.now()).days

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Продлить",            callback_data="plans")],
        [InlineKeyboardButton(text="🔑 Показать код доступа", callback_data="show_key")],
        [InlineKeyboardButton(text="📖 Инструкция",          callback_data="instructions")],
    ])
    await cb.message.edit_text(
        f"👤 <b>Твоя подписка</b>\n\n"
        f"Тариф: {PLANS[sub['plan_key']]['name']}\n"
        f"До: {expires.strftime('%d.%m.%Y')}\n"
        f"Осталось: {days_left} дн.",
        reply_markup=kb,
        parse_mode="HTML"
    )
    await cb.answer()


@router.callback_query(F.data == "show_key")
async def show_key(cb: CallbackQuery):
    sub = None  # get_active_subscription(cb.from_user.id)
    if sub and sub.get("access_key"):
        await cb.message.answer(
            f"🔑 <b>Твой код доступа:</b>\n\n"
            f"<code>{sub['access_key']}</code>\n\n"
            f"Введи его в приложении Happ.\n"
            f"Инструкция: /happ",
            parse_mode="HTML"
        )
    await cb.answer()


# ── Инструкция Happ ───────────────────────────────────────
HAPP_INSTRUCTIONS = (
    "📱 <b>Как активировать подписку в Happ</b>\n\n"
    "<b>Шаг 1.</b> Скачай приложение <b>Happ</b>\n"
    "  • iOS: App Store → поиск «Happ»\n"
    "  • Android: Google Play → поиск «Happ»\n\n"
    "<b>Шаг 2.</b> Открой приложение и перейди в раздел <b>«Активация»</b>\n\n"
    "<b>Шаг 3.</b> Нажми <b>«Ввести код доступа»</b>\n\n"
    "<b>Шаг 4.</b> Вставь полученный код в формате <code>XXXX-XXXX-XXXX-XXXX</code>\n\n"
    "<b>Шаг 5.</b> Нажми <b>«Подтвердить»</b> — готово! 🎉\n\n"
    "❓ Проблемы? Пиши в поддержку: @your_support"
)


@router.callback_query(F.data == "instructions")
async def show_instructions(cb: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="← Назад", callback_data="back_start")]
    ])
    await cb.message.edit_text(HAPP_INSTRUCTIONS, reply_markup=kb, parse_mode="HTML")
    await cb.answer()


@router.message(Command("happ"))
async def cmd_happ(msg: Message):
    await msg.answer(HAPP_INSTRUCTIONS, parse_mode="HTML")


@router.callback_query(F.data == "back_start")
async def back_start(cb: CallbackQuery):
    await cb.message.edit_text(
        WELCOME_TEXT, reply_markup=main_keyboard(), parse_mode="HTML"
    )
    await cb.answer()


# ── /help ─────────────────────────────────────────────────
@router.message(Command("help"))
async def cmd_help(msg: Message):
    await msg.answer(
        "ℹ️ <b>Помощь</b>\n\n"
        "/start — главное меню\n"
        "/happ — инструкция по активации подписки\n\n"
        "Вопросы? Пиши @your_support_username",
        parse_mode="HTML"
    )

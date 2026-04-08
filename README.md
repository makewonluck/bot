# VPN Shield Bot — инструкция по запуску

## Структура проекта

```
vpn_bot/
├── bot.py              # точка входа
├── config.py           # все настройки
├── requirements.txt
├── .env.example        # шаблон переменных окружения
├── db/
│   └── database.py     # SQLite, все запросы
├── handlers/
│   └── handlers.py     # команды и кнопки бота
└── services/
    ├── cryptobot.py    # CryptoBot API (TON-оплата)
    └── vpn.py          # 3x-ui API (создание клиентов)
```

## Шаг 1 — Подготовка

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Заполни .env своими данными
```

## Шаг 2 — Получить токены

**Telegram Bot:**
1. Напиши @BotFather → /newbot
2. Скопируй BOT_TOKEN

**CryptoBot:**
1. Напиши @CryptoBot → Pay → Create App
2. Скопируй CRYPTOBOT_TOKEN
3. Там же настрой Webhook URL: https://your-domain.com/cryptobot

## Шаг 3 — Настроить 3x-ui

1. Зайди в панель 3x-ui
2. Inbounds → найди свой VLESS Reality inbound
3. Запомни его ID (цифра в списке)
4. Убедись что API включён: Settings → Enable API → порт 2053

## Шаг 4 — Публичный URL для webhook

Для теста (локально):
```bash
ngrok http 8080
# Скопируй https://xxxx.ngrok.io в WEBHOOK_URL
```

Для продакшена — nginx + certbot на своём домене:
```nginx
location /telegram {
    proxy_pass http://127.0.0.1:8080/telegram;
}
location /cryptobot {
    proxy_pass http://127.0.0.1:8080/cryptobot;
}
```

## Шаг 5 — Запуск

```bash
python bot.py
```

## Поток оплаты

```
Пользователь → /start
     ↓
Выбирает тариф → бот создаёт инвойс в CryptoBot
     ↓
Пользователь оплачивает в Telegram Wallet (TON)
     ↓
CryptoBot → POST /cryptobot (webhook)
     ↓
Бот создаёт клиента в 3x-ui → получает VLESS-ключ
     ↓
Бот отправляет ключ пользователю
```

## Если у тебя не 3x-ui

В `services/vpn.py` раскомментируй блок внизу файла и
подставь вызов своего скрипта генерации ключа.

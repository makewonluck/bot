# config.py — все настройки в одном месте
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_API") or os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN")
CRYPTOBOT_TOKEN = os.getenv("BOT_API_CRYPTOBOT") or os.getenv("CRYPTOBOT_TOKEN", "YOUR_CRYPTOBOT_TOKEN")

# Адрес твоего сервера с 3x-ui (или другой панелью)
VPN_API_URL = os.getenv("VPN_API_URL", "http://YOUR_SERVER_IP:2053")
VPN_API_USER = os.getenv("VPN_API_USER", "admin")
VPN_API_PASS = os.getenv("VPN_API_PASS", "admin")

# ID inbound в 3x-ui (смотри в панели)
VPN_INBOUND_ID = int(os.getenv("VPN_INBOUND_ID", "1"))

# Тарифы: (название, дней, TON, рублей)
PLANS = {
    "1m": {"name": "1 месяц",  "days": 30,  "ton": 0.1,  "rub": 199},
    "3m": {"name": "3 месяца", "days": 90,  "ton": 6.5,  "rub": 499},
    "1y": {"name": "1 год",    "days": 365, "ton": 22.0, "rub": 1490},
}

WEBHOOK_URL = os.getenv("WEBHOOK_URL", "https://YOUR_DOMAIN/webhook")
CRYPTOBOT_WEBHOOK_PATH = "/cryptobot"

BOT_PORT = int(os.getenv("BOT_PORT", "9090"))

# MySQL
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "vpnbot")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DB = os.getenv("MYSQL_DB", "vpnbot")

# СБП — реквизиты получателя (для отображения пользователю)
SBP_PHONE = os.getenv("SBP_PHONE", "+7XXXXXXXXXX")
SBP_BANK  = os.getenv("SBP_BANK",  "Сбербанк")
SBP_NAME  = os.getenv("SBP_NAME",  "Иван И.")


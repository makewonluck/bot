# services/cryptobot.py — работа с CryptoBot API
import hmac
import hashlib
import json
import httpx
from config import CRYPTOBOT_TOKEN

BASE = "https://pay.crypt.bot/api"


async def create_invoice(amount_ton: float, plan_key: str, user_id: int) -> dict:
    """Создаём инвойс в CryptoBot, получаем ссылку для оплаты."""
    async with httpx.AsyncClient() as client:
        r = await client.post(
            f"{BASE}/createInvoice",
            headers={"Crypto-Pay-API-Token": CRYPTOBOT_TOKEN},
            json={
                "asset": "TON",
                "amount": str(round(amount_ton, 2)),
                "description": "Подписка на защищённый канал",
                "payload": json.dumps({"user_id": user_id, "plan": plan_key}),
                "expires_in": 3600,          # инвойс живёт 1 час
                "allow_comments": False,
                "allow_anonymous": True,
            }
        )
        data = r.json()
        if not data.get("ok"):
            raise RuntimeError(f"CryptoBot error: {data}")
        return data["result"]   # содержит invoice_id, bot_invoice_url


def verify_webhook(body: bytes, signature: str) -> bool:
    """Проверяем подпись входящего вебхука от CryptoBot."""
    secret = hashlib.sha256(CRYPTOBOT_TOKEN.encode()).digest()
    expected = hmac.new(secret, body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

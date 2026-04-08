# services/vpn.py — интеграция с 3x-ui REST API
# Документация 3x-ui API: https://github.com/MHSanaei/3x-ui
import uuid
import httpx
from datetime import datetime, timedelta
from config import VPN_API_URL, VPN_API_USER, VPN_API_PASS, VPN_INBOUND_ID


class XUIClient:
    def __init__(self):
        self.base = VPN_API_URL.rstrip("/")
        self.session_cookie = None

    async def _login(self, client: httpx.AsyncClient):
        r = await client.post(
            f"{self.base}/login",
            data={"username": VPN_API_USER, "password": VPN_API_PASS}
        )
        # 3x-ui возвращает session cookie
        self.session_cookie = r.cookies

    async def add_client(self, days: int, label: str = "") -> dict:
        """
        Создаёт нового клиента в inbound и возвращает:
          { uuid, vless_key }
        """
        client_uuid = str(uuid.uuid4())
        expire_ms = int((datetime.now() + timedelta(days=days)).timestamp() * 1000)

        client_cfg = {
            "id": client_uuid,
            "flow": "xtls-rprx-vision",
            "email": f"user_{client_uuid[:8]}",   # уникальный email внутри панели
            "limitIp": 3,                          # макс. одновременных подключений
            "totalGB": 0,                          # 0 = безлимит
            "expiryTime": expire_ms,
            "enable": True,
            "tgId": "",
            "subId": label,
        }

        async with httpx.AsyncClient(cookies=self.session_cookie, verify=False) as client:
            if not self.session_cookie:
                await self._login(client)

            r = await client.post(
                f"{self.base}/panel/api/inbounds/addClient",
                json={"id": VPN_INBOUND_ID, "settings": f'{{"clients":[{client_cfg}]}}'}
            )
            if not r.json().get("success"):
                raise RuntimeError(f"3x-ui add client failed: {r.text}")

        # Получаем данные inbound чтобы собрать vless:// ссылку
        vless_key = await self._build_vless_key(client_uuid)
        return {"uuid": client_uuid, "vless_key": vless_key}

    async def _build_vless_key(self, client_uuid: str) -> str:
        """Собирает готовую vless:// строку для клиента."""
        async with httpx.AsyncClient(cookies=self.session_cookie, verify=False) as client:
            r = await client.get(
                f"{self.base}/panel/api/inbounds/get/{VPN_INBOUND_ID}"
            )
            inbound = r.json()["obj"]

        # Парсим нужные поля из inbound
        host = inbound.get("remark", "server")
        port = inbound["port"]
        stream = inbound.get("streamSettings", "{}")

        import json
        stream_cfg = json.loads(stream) if isinstance(stream, str) else stream
        sni = stream_cfg.get("realitySettings", {}).get("serverNames", ["google.com"])[0]
        public_key = stream_cfg.get("realitySettings", {}).get("settings", {}).get("publicKey", "")
        short_id = stream_cfg.get("realitySettings", {}).get("shortIds", [""])[0]

        # Собираем VLESS Reality ключ
        key = (
            f"vless://{client_uuid}@{inbound.get('listen') or 'YOUR_SERVER_IP'}:{port}"
            f"?type=tcp&security=reality"
            f"&sni={sni}&fp=chrome"
            f"&pbk={public_key}&sid={short_id}"
            f"&flow=xtls-rprx-vision"
            f"#{host}"
        )
        return key

    async def disable_client(self, client_uuid: str):
        """Деактивирует клиента (при истечении подписки)."""
        async with httpx.AsyncClient(cookies=self.session_cookie, verify=False) as client:
            if not self.session_cookie:
                await self._login(client)
            await client.post(
                f"{self.base}/panel/api/inbounds/{VPN_INBOUND_ID}/clientIps/{client_uuid}",
            )


xui = XUIClient()


# --- Если у тебя НЕ 3x-ui, а просто скрипт ---
# Закомментируй класс выше и раскомментируй это:
#
# import subprocess
#
# async def add_client(days: int, label: str = "") -> dict:
#     client_uuid = str(uuid.uuid4())
#     # вызываем свой скрипт генерации ключа
#     result = subprocess.run(
#         ["bash", "/opt/vpn/add_user.sh", client_uuid, str(days)],
#         capture_output=True, text=True
#     )
#     vless_key = result.stdout.strip()
#     return {"uuid": client_uuid, "vless_key": vless_key}

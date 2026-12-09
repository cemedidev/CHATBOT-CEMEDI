import asyncio
import hashlib
import hmac
import json

import httpx

from app import config, main, whatsapp
from app.main import extract_messages, is_duplicate, mark_delivered, valid_signature


def _sign(secret: str, body: bytes) -> str:
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def test_firma_rechazada_sin_app_secret(monkeypatch):
    monkeypatch.setattr(config, "APP_SECRET", "")
    assert valid_signature(b"{}", None) is False


def test_firma_valida(monkeypatch):
    monkeypatch.setattr(config, "APP_SECRET", "secreto-prueba")
    body = b'{"object":"whatsapp_business_account"}'

    assert valid_signature(body, _sign("secreto-prueba", body)) is True
    assert valid_signature(body, "sha256=deadbeef") is False
    assert valid_signature(body, None) is False


def test_deduplicacion_de_mensajes():
    message_id = "wamid.TEST-DEDUP-UNICO-1"

    assert is_duplicate(message_id) is False
    mark_delivered(message_id)
    assert is_duplicate(message_id) is True
    assert is_duplicate("") is False


def test_extract_messages_incluye_id():
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "id": "wamid.1",
                                    "from": "593999999999",
                                    "type": "text",
                                    "text": {"body": "hola"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }

    assert extract_messages(payload) == [
        {"id": "wamid.1", "from": "593999999999", "text": "hola"}
    ]


def test_webhook_reintenta_solo_envios_fallidos(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "HANDOFF_DB_PATH", tmp_path / "handoff.sqlite3")
    secret = "test-secret"
    monkeypatch.setattr(config, "APP_SECRET", secret)
    monkeypatch.setattr(config, "WHATSAPP_TOKEN", "test-token")
    monkeypatch.setattr(config, "PHONE_NUMBER_ID", "123")
    calls = []
    recipients = ("593900000001", "593900000002")

    def graph_response(request):
        message = json.loads(request.content)
        recipient = message["to"]
        assert message["type"] == "interactive"
        menu = message["interactive"]
        assert menu["type"] == "list"
        assert menu["action"]["button"] == "Ver menú"
        rows = menu["action"]["sections"][0]["rows"]
        assert [row["id"] for row in rows] == [f"menu:{number}" for number in range(1, 8)]
        assert rows[0]["title"] == "📁 Servicios"
        assert rows[5]["title"] == "🙋 Hablar con recepción"
        assert all(len(row["title"].encode("utf-16-le")) // 2 <= 24 for row in rows)
        assert "Bienvenido" in menu["body"]["text"]
        calls.append(recipient)
        status = 503 if recipient == recipients[1] and calls.count(recipient) == 1 else 200
        return httpx.Response(status)

    async_client = httpx.AsyncClient

    def graph_client(**kwargs):
        return async_client(transport=httpx.MockTransport(graph_response), **kwargs)

    monkeypatch.setattr(whatsapp.httpx, "AsyncClient", graph_client)
    messages = [
        {"id": f"wamid.retry.{index}", "from": recipient, "type": "text", "text": {"body": "hola"}}
        for index, recipient in enumerate(recipients)
    ]
    body = json.dumps({"entry": [{"changes": [{"value": {"messages": messages}}]}]}).encode()
    headers = {"x-hub-signature-256": _sign(secret, body)}

    async def check():
        async with main.lifespan(main.app), async_client(
            transport=httpx.ASGITransport(app=main.app), base_url="http://test"
        ) as client:
            first = await client.post("/webhook", content=body, headers=headers)
            assert first.status_code == 503
            second = await client.post("/webhook", content=body, headers=headers)
            assert second.status_code == 200

    asyncio.run(check())
    assert calls == [recipients[0], recipients[1], recipients[1]]

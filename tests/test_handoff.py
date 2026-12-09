import asyncio
import json
from types import SimpleNamespace

import httpx

from app import config, handoff, main
from test_main import _sign


def test_traspaso_inactividad_y_reactivacion(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "APP_SECRET", "test-secret")
    monkeypatch.setattr(config, "PHONE_NUMBER_ID", "123")
    monkeypatch.setattr(config, "HANDOFF_DB_PATH", tmp_path / "handoff.sqlite3")
    monkeypatch.setattr(config, "HANDOFF_IDLE_SECONDS", 1800)
    clock = SimpleNamespace(time=lambda: 10_000 + clock.elapsed, elapsed=0)
    monkeypatch.setattr(handoff, "time", clock)
    sent = []
    phone = "593900000003"

    async def send(to, body, *, user_id=None):
        sent.append((to, body))

    monkeypatch.setattr(handoff, "send_text", send)

    async def webhook(client, label, text="", *, operator=False, sender=phone, user_id=None, menu_row=None):
        event = {"id": label, "timestamp": str(int(clock.time())), "type": "text",
                 "text": {"body": text}}
        if menu_row:
            event["type"] = "interactive"
            event["interactive"] = {"type": "list_reply", "list_reply": {"id": menu_row}}
        if sender:
            event["to" if operator else "from"] = sender
        if user_id:
            event["to_user_id" if operator else "from_user_id"] = user_id
        key = "message_echoes" if operator else "messages"
        field = "smb_message_echoes" if operator else "messages"
        value = {"metadata": {"phone_number_id": "123"}, key: [event]}
        body = json.dumps({"entry": [{"changes": [{"field": field, "value": value}]}]}).encode()
        headers = {"x-hub-signature-256": _sign(config.APP_SECRET, body)}
        response = await client.post("/webhook", content=body, headers=headers)
        assert response.status_code == 200

    async def check():
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            async with main.lifespan(main.app):
                await webhook(client, "handoff.services", "Buenos dias, que servicios tienen?")
                assert "Laboratorio" in sent[-1][1]
                await webhook(client, "handoff.request", menu_row="menu:6")
                assert sent[-1] == (phone, handoff.CONFIRMATION)
                await webhook(client, "handoff.request", "Quiero hablar con una persona")
                clock.elapsed = 1801
                await main.app.state.handoff.close_inactive()
                await webhook(client, "handoff.wait", "Sigo esperando")
                assert len(sent) == 2
                await webhook(
                    client, "handoff.operator", "Hola, soy de recepcion",
                    operator=True, user_id="EC.test",
                )

            async with main.lifespan(main.app):
                clock.elapsed = 3000
                await webhook(
                    client, "handoff.followup", "Gracias, me falta un detalle",
                    sender=None, user_id="EC.test",
                )
                await webhook(client, "handoff.other", "horario", sender="593900000004")
                assert len(sent) == 3 and "07:00" in sent[-1][1]
                clock.elapsed = 4799
                await main.app.state.handoff.close_inactive()
                assert len(sent) == 3
                clock.elapsed = 4800
                await main.app.state.handoff.close_inactive()
                await main.app.state.handoff.close_inactive()
                assert len(sent) == 4 and sent[-1] == (phone, handoff.CLOSURE)
                await webhook(client, "handoff.resumed", "Hola, me olvide de preguntar el horario")
                assert len(sent) == 5 and "07:00" in sent[-1][1]
                await webhook(client, "handoff.second", "Quiero hablar con una persona")
                assert len(sent) == 6 and sent[-1] == (phone, handoff.CONFIRMATION)

    asyncio.run(check())

import httpx

from . import config
from .router import MENU_OPTIONS

MAX_TEXT_LENGTH = 4096


MENU_TITLES = {
    "servicios": "📁 Servicios",
    "horario": "🕒 Horarios",
    "ubicacion": "📍 Ubicación",
    "plataformas": "📋 Consultar resultados",
    "domicilio": "🏠 Atención a domicilio",
    "humano": "🙋 Hablar con recepción",
    "privacidad": "🔒 Privacidad",
}


async def send_text(to: str | None, body: str, *, user_id: str | None = None) -> None:
    await _send_message(to, user_id, {"type": "text", "text": {"body": body[:MAX_TEXT_LENGTH]}})


async def send_menu(to: str | None, body: str, *, user_id: str | None = None) -> None:
    await _send_message(to, user_id, {
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {"text": body[:1024]},
            "action": {
                "button": "Ver menú",
                "sections": [{
                    "title": "Menú principal",
                    "rows": [
                        {"id": f"menu:{number}", "title": MENU_TITLES[intent]}
                        for number, intent in MENU_OPTIONS.items()
                    ],
                }],
            },
        },
    })


async def _send_message(to: str | None, user_id: str | None, message: dict) -> None:
    if not config.WHATSAPP_TOKEN or not config.PHONE_NUMBER_ID:
        raise RuntimeError("Faltan WHATSAPP_TOKEN o PHONE_NUMBER_ID")

    url = (
        "https://graph.facebook.com/"
        f"{config.GRAPH_API_VERSION}/{config.PHONE_NUMBER_ID}/messages"
    )
    headers = {"Authorization": f"Bearer {config.WHATSAPP_TOKEN}"}
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        **({"to": to} if to else {"recipient": user_id}),
        **message,
    }

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()

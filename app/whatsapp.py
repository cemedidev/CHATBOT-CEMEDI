import httpx

from . import config

MAX_TEXT_LENGTH = 4096


async def send_text(to: str | None, body: str, *, user_id: str | None = None) -> None:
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
        "type": "text",
        "text": {"body": body[:MAX_TEXT_LENGTH]},
    }

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()

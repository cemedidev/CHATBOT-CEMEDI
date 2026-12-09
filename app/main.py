import asyncio
import hashlib
import hmac
import json
import logging
import time
from collections import OrderedDict
from contextlib import asynccontextmanager, suppress
from html import escape
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from . import config
from .handoff import Handoff
from .router import MENU_OPTIONS, build_reply

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    handoff = Handoff(config.HANDOFF_DB_PATH, config.HANDOFF_IDLE_SECONDS)
    app.state.handoff = handoff
    task = asyncio.create_task(handoff.run())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        handoff.close()


app = FastAPI(title="CEDEMI Bot", version="1.0.0", lifespan=lifespan)

DEDUP_MAX = 1000
DEDUP_TTL_SECONDS = 600
_seen_messages: "OrderedDict[str, float]" = OrderedDict()
_in_flight: set[str] = set()


class DemoRequest(BaseModel):
    message: str


@app.get("/", response_class=HTMLResponse)
async def demo_page() -> str:
    page = (config.BASE_DIR / "web" / "index.html").read_text(encoding="utf-8")
    return page.replace("__DEMO_WELCOME__", escape(build_reply("hola"), quote=True), 1)


@app.post("/demo")
async def demo_reply(payload: DemoRequest) -> dict:
    return {"reply": build_reply(payload.message)}


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/webhook")
async def verify_webhook(request: Request) -> Response:
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge", "")

    if mode == "subscribe" and token == config.VERIFY_TOKEN:
        return Response(content=challenge, media_type="text/plain")

    raise HTTPException(status_code=403, detail="Verificación fallida")


@app.post("/webhook")
async def receive_webhook(request: Request) -> dict:
    raw_body = await request.body()
    signature = request.headers.get("x-hub-signature-256")

    if not valid_signature(raw_body, signature):
        raise HTTPException(status_code=403, detail="Firma inválida")

    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError:
        logger.warning("Payload no es JSON válido")
        return {"status": "ignored"}

    retry_needed = False
    for message in extract_messages(payload):
        message_id = message["id"]
        if is_duplicate(message_id):
            logger.info("Mensaje duplicado ignorado: %s", message_id[-8:])
            continue
        if message_id in _in_flight:
            retry_needed = True
            continue

        if message_id:
            _in_flight.add(message_id)
        try:
            handoff = request.app.state.handoff
            if message.get("operator"):
                await handoff.operator_message(
                    message["from"], message.get("user_id"), message.get("timestamp")
                )
            else:
                await handoff.customer_message(
                    message["from"], message.get("user_id"), message["text"],
                    message.get("timestamp"),
                )
            mark_delivered(message_id)
        except Exception:
            logger.exception("Error procesando el mensaje de WhatsApp")
            retry_needed = True
        finally:
            _in_flight.discard(message_id)

    if retry_needed:
        raise HTTPException(status_code=503, detail="Hay mensajes sin confirmar")
    return {"status": "ok"}


def is_duplicate(message_id: Optional[str]) -> bool:
    """Evita responder dos veces al mismo mensaje si Meta reintenta el webhook."""
    if not message_id:
        return False

    now = time.monotonic()
    while _seen_messages:
        _, seen_at = next(iter(_seen_messages.items()))
        if now - seen_at <= DEDUP_TTL_SECONDS:
            break
        _seen_messages.popitem(last=False)

    return message_id in _seen_messages


def mark_delivered(message_id: Optional[str]) -> None:
    if message_id:
        _seen_messages[message_id] = time.monotonic()
        if len(_seen_messages) > DEDUP_MAX:
            _seen_messages.popitem(last=False)


def valid_signature(raw_body: bytes, signature: Optional[str]) -> bool:
    if not config.APP_SECRET:
        logger.error("APP_SECRET no configurado; se rechaza la petición")
        return False

    if not signature or not signature.startswith("sha256="):
        return False

    expected = hmac.new(
        config.APP_SECRET.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()
    received = signature[len("sha256=") :]
    return hmac.compare_digest(expected, received)


def extract_messages(payload: dict) -> List[dict]:
    messages = []

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            metadata = value.get("metadata", {})
            phone_id = metadata.get("phone_number_id")
            if config.PHONE_NUMBER_ID and phone_id and phone_id != config.PHONE_NUMBER_ID:
                continue
            for echo in value.get("message_echoes", []):
                phone, user_id = echo.get("to"), echo.get("to_user_id")
                if phone or user_id:
                    messages.append({
                        "id": echo.get("id", ""), "from": phone, "user_id": user_id,
                        "timestamp": event_timestamp(echo), "operator": True,
                    })
            for message in value.get("messages", []):
                sender, user_id = message.get("from"), message.get("from_user_id")
                if not sender and not user_id:
                    continue

                if message.get("type") == "text":
                    text = message.get("text", {}).get("body", "")
                elif message.get("type") == "interactive":
                    selection = message.get("interactive", {})
                    if selection.get("type") != "list_reply":
                        continue
                    row_id = selection.get("list_reply", {}).get("id", "")
                    prefix, _, text = row_id.partition(":")
                    if prefix != "menu" or text not in MENU_OPTIONS:
                        continue
                else:
                    text = ""

                messages.append(
                    {
                        "id": message.get("id", ""),
                        "from": sender,
                        "text": text,
                        **({"user_id": user_id} if user_id else {}),
                        **({"timestamp": event_timestamp(message)} if "timestamp" in message else {}),
                    }
                )

    return messages


def event_timestamp(event: dict) -> float | None:
    value = str(event.get("timestamp", ""))
    return int(value) if value.isascii() and value.isdecimal() and len(value) <= 12 else None

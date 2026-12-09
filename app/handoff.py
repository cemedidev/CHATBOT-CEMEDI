import asyncio
import logging
import sqlite3
import time
from contextlib import closing

from . import config
from .router import resolve_reply
from .whatsapp import send_menu, send_text

logger = logging.getLogger(__name__)
CONFIRMATION = "Te atenderá una persona de CEMEDI por este mismo chat."
CLOSURE = (
    "La atención con recepción se cerró por inactividad. "
    "Si necesitas algo más, puedes escribirme aquí."
)
SERVICE_WINDOW = 24 * 60 * 60


class Handoff:
    def __init__(self, path, idle_seconds):
        self.idle_seconds = idle_seconds
        self.locks = [asyncio.Lock() for _ in range(64)]
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        with self.db:
            self.db.execute("""
                CREATE TABLE IF NOT EXISTS handoff (
                    chat TEXT PRIMARY KEY,
                    phone TEXT,
                    user_id TEXT,
                    operator_at REAL,
                    customer_at REAL
                )
            """)

    def close(self):
        self.db.close()

    def _save(self, chat, phone, user_id, operator_at, customer_at):
        with self.db:
            self.db.execute("""
                INSERT INTO handoff VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(chat) DO UPDATE SET
                    phone = excluded.phone, user_id = excluded.user_id,
                    operator_at = excluded.operator_at, customer_at = excluded.customer_at
            """, (chat, phone, user_id, operator_at, customer_at))

    def _get(self, chat):
        return self.db.execute("SELECT * FROM handoff WHERE chat = ?", (chat,)).fetchone()

    def _chat_key(self, phone, user_id):
        # Some Meta events omit the phone number but include the scoped ID.
        row = self.db.execute(
            "SELECT chat FROM handoff WHERE user_id = ? OR phone = ? LIMIT 1",
            (user_id, phone),
        ).fetchone()
        return row["chat"] if row else user_id or phone

    def _lock(self, chat):
        return self.locks[hash(chat) % len(self.locks)]

    async def _send(self, phone, user_id, text):
        if phone:
            await send_text(phone, text)
        else:
            await send_text(None, text, user_id=user_id)

    async def _expire(self, row, now):
        if row is None or row["operator_at"] is None:
            return False
        customer_at = row["customer_at"]
        last_activity = max(row["operator_at"], customer_at or 0)
        if now - last_activity < self.idle_seconds:
            return False
        if customer_at is not None and time.time() - customer_at < SERVICE_WINDOW:
            await self._send(row["phone"], row["user_id"], CLOSURE)
        with self.db:
            self.db.execute("DELETE FROM handoff WHERE chat = ?", (row["chat"],))
        return True

    async def customer_message(self, phone, user_id, text, timestamp=None):
        chat = self._chat_key(phone, user_id)
        async with self._lock(chat):
            now = time.time()
            timestamp = now if timestamp is None else min(timestamp, now)
            row = self._get(chat)
            # A delayed webhook that arrived before the deadline is activity.
            if row is not None and not await self._expire(row, timestamp):
                self._save(
                    chat, phone or row["phone"], user_id or row["user_id"],
                    row["operator_at"], max(timestamp, row["customer_at"] or 0),
                )
                return
            intent, reply = resolve_reply(text)
            if intent == "humano":
                await self._send(phone, user_id, CONFIRMATION)
                self._save(chat, phone, user_id, None, timestamp)
                return
            if intent == "bienvenida":
                await send_menu(phone, reply, user_id=user_id)
                return
            await self._send(phone, user_id, reply)

    async def operator_message(self, phone, user_id, timestamp=None):
        chat = self._chat_key(phone, user_id)
        async with self._lock(chat):
            now = time.time()
            timestamp = now if timestamp is None else min(timestamp, now)
            row = self._get(chat)
            if row is None:
                if now - timestamp < self.idle_seconds:
                    self._save(chat, phone, user_id, timestamp, None)
                return
            self._save(
                chat, phone or row["phone"], user_id or row["user_id"],
                max(timestamp, row["operator_at"] or 0), row["customer_at"],
            )

    async def close_inactive(self):
        now = time.time()
        with closing(self.db.execute(
            """SELECT chat FROM handoff WHERE operator_at <= ?
               AND (customer_at IS NULL OR customer_at <= ?)""",
            (now - self.idle_seconds, now - self.idle_seconds),
        )) as cursor:
            chats = cursor.fetchall()
        for (chat,) in chats:
            async with self._lock(chat):
                try:
                    await self._expire(self._get(chat), time.time())
                except Exception:
                    logger.exception("Error cerrando una atención humana")

    async def run(self):
        while True:
            await asyncio.sleep(config.HANDOFF_CHECK_SECONDS)
            try:
                await self.close_inactive()
            except Exception:
                logger.exception("Error revisando las atenciones humanas")

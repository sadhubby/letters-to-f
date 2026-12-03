"""Vercel serverless entry point for the Telegram webhook.

Telegram POSTs each update here; we process it with the same handlers
main.py uses, reply, and exit. Nothing runs between messages.
"""
import asyncio
import hmac
import json
import os
import sys
from http.server import BaseHTTPRequestHandler

# Make the project root importable (config.py, handlers.py, render/).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters

from config import BOT_TOKEN
from handlers import handle_poem, start_command

WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")


async def process(data: dict) -> None:
    app = ApplicationBuilder().token(BOT_TOKEN).updater(None).build()
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_poem))
    async with app:
        await app.process_update(Update.de_json(data, app.bot))


class handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        self._send(200, "Letters for Fiona is up.")

    def do_POST(self):
        token = self.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not WEBHOOK_SECRET or not hmac.compare_digest(token, WEBHOOK_SECRET):
            self._send(403, "forbidden")
            return

        length = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(length))
            asyncio.run(process(data))
        except Exception as e:
            # Still answer 200 so Telegram doesn't keep retrying a bad update.
            print(f"Error processing update: {e}")
        self._send(200, "ok")

import os
import json
from dotenv import load_dotenv
from telethon import TelegramClient
from telethon.tl.custom.message import Message
from typing import List, Dict


class TelegramScraper:
    def __init__(self, session_name: str, api_id: int, api_hash: str):
        """Initialize Telegram client session"""
        self.client = TelegramClient(session_name, api_id, api_hash)

    async def start(self):
        """Start client session and ensure authorization"""
        await self.client.start()
        if not await self.client.is_user_authorized():
            raise PermissionError("❌ Client not authorized. Please log in again.")
        me = await self.client.get_me()
        print(f"✅ Session active. Logged in as: {me.username or me.first_name}")

    async def fetch_messages(self, channel: str, limit: int = 5) -> List[Dict]:
        """Fetch recent messages from a single Telegram channel"""
        msgs: List[Message] = await self.client.get_messages(channel, limit=limit)
        return [
            {
                "id": m.id,
                "date": str(m.date),
                "text": (m.text or "[No text content]").strip(),
                "channel": channel,
            }
            for m in msgs
        ]

    async def fetch_from_channels(self, channels: List[str], limit: int = 5) -> List[Dict]:
        """Fetch messages from multiple channels"""
        all_messages = []
        for channel in channels:
            msgs = await self.fetch_messages(channel, limit)
            all_messages.extend(msgs)
        return all_messages

    @staticmethod
    def save_to_file(messages: List[Dict], filename: str):
        """Save messages to JSON file (append new ones if file exists)"""
        if os.path.exists(filename):
            with open(filename, "r", encoding="utf-8") as f:
                existing = json.load(f)
        else:
            existing = []

        # Avoid duplicates by message ID
        existing_ids = {msg["id"] for msg in existing}
        new_messages = [m for m in messages if m["id"] not in existing_ids]

        existing.extend(new_messages)

        with open(filename, "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2, ensure_ascii=False)

        print(f"💾 Saved {len(new_messages)} new messages to {filename}")


# ---------- Example usage ----------
if __name__ == "__main__":
    load_dotenv()
    api_id = int(os.getenv("TG_API_ID"))
    api_hash = os.getenv("TG_API_HASH")
    filename = "telegram_news.json"

    scraper = TelegramScraper("mysession", api_id, api_hash)

    '''channels_to_fetch = [
        "DNAindia",
        "AsianNewsNetwork",
        "TheHinduFeed",
        "AltNewsIn",
        "TheNewsMinutes",
        "News18dotcom",
        "TheWire_In",
        "Scroll_In",
        "ThePrintIndia",
        "HindiKhabre",
        "theweekmagazine",
        "boomfactcheck",
        "deccanheraldnews",
        "ieexplained",
        "indianexpress",
        "NDTVbot",
        "TheQuint"
    ]'''

    channels_to_fetch = [
        "DNAindia",
        "News18dotcom",
        "TheWire_In",
    ]

    with scraper.client:
        scraper.client.loop.run_until_complete(scraper.start())
        msgs = scraper.client.loop.run_until_complete(
            scraper.fetch_from_channels(channels_to_fetch, limit=5)
        )
        scraper.save_to_file(msgs, filename)

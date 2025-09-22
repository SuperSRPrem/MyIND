import os
import json
from dotenv import load_dotenv
from telethon import TelegramClient, events
from typing import List, Dict
import asyncio


# -------------------- BotScraper --------------------
class BotScraper:
    def __init__(
            self,
            name: str,
            api_id: int,
            api_hash: str,
            filename: str = None,
            flags_file: str = None,
            channels: List[str] = None,
            override_mode: bool = False
    ):
        """Flexible Bot instance"""
        self.name = name
        self.api_id = api_id
        self.api_hash = api_hash
        self.client = TelegramClient(name, api_id, api_hash)

        self.filename = filename or f"{name}_messages.json"
        self.flags_file = flags_file or f"{name}_flags.json"

        self.first_time_flags = self.load_flags()
        self.override_mode = override_mode
        self.channels = channels or []

    # -------------------- Persistent Flags --------------------
    def load_flags(self) -> dict:
        if os.path.exists(self.flags_file):
            with open(self.flags_file, "r", encoding="utf-8") as f:
                try:
                    return json.load(f)
                except json.JSONDecodeError:
                    return {}
        return {}

    def save_flags(self):
        with open(self.flags_file, "w", encoding="utf-8") as f:
            json.dump(self.first_time_flags, f, indent=2)

    # -------------------- Bot Methods --------------------
    async def start(self):
        await self.client.start()
        if not await self.client.is_user_authorized():
            raise PermissionError(f"❌ {self.name} not authorized.")
        me = await self.client.get_me()
        print(f"✅ {self.name} active. Logged in as: {me.username or me.first_name}")

    async def fetch_messages(self, channel: str, limit: int = 20) -> List[Dict]:
        msgs = await self.client.get_messages(channel, limit=limit)
        return [
            {
                "id": m.id,
                "channel_id": getattr(m.chat, "username", None) or getattr(m.peer_id, "channel_id", None),
                "channel_username": channel,
                "date": str(m.date),
                "text": (m.text or "[No text content]").strip(),
            }
            for m in msgs
        ]

    def save_to_file(self, messages: List[Dict]):
        if os.path.exists(self.filename):
            with open(self.filename, "r", encoding="utf-8") as f:
                existing = json.load(f)
        else:
            existing = []

        existing_ids = {(msg["channel_id"], msg["id"]) for msg in existing}
        new_messages = [m for m in messages if (m["channel_id"], m["id"]) not in existing_ids]
        existing.extend(new_messages)

        with open(self.filename, "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2, ensure_ascii=False)

        print(f"💾 {self.name} saved {len(new_messages)} new messages to {self.filename}")

    async def setup_channel(self, channel: str):
        if self.override_mode or self.first_time_flags.get(channel, True):
            msgs = await self.fetch_messages(channel, limit=20)
            self.save_to_file(msgs)
            self.first_time_flags[channel] = False
            self.save_flags()
            print(f"📥 {self.name} fetched initial/override for {channel}")
        else:
            print(f"🔄 {self.name}: {channel} already initialized, listening only.")

    def enable_listening(self):
        @self.client.on(events.NewMessage(chats=self.channels))
        async def handler(event):
            msg = {
                "id": event.message.id,
                "channel_id": getattr(event.chat, "username", None) or "unknown",
                "channel_username": getattr(event.chat, "username", None) or "unknown",
                "date": str(event.message.date),
                "text": (event.message.text or "[No text content]").strip(),
            }
            self.save_to_file([msg])
            if self.first_time_flags.get(msg["channel_id"], True):
                self.first_time_flags[msg["channel_id"]] = False
                self.save_flags()
            print(f"👂 {self.name} captured new message from {msg['channel_username']}")

    async def run(self):
        for channel in self.channels:
            await self.setup_channel(channel)

        if not self.override_mode:
            self.enable_listening()
            print(f"🔔 {self.name} listening...")
            await self.client.run_until_disconnected()
        else:
            print(f"🚫 {self.name} override mode: fetched recent only.")


# -------------------- BotManager --------------------
class BotManager:
    def __init__(self, api_id: int, api_hash: str):
        self.api_id = api_id
        self.api_hash = api_hash
        self.bots = {}

    def create_bot(
            self,
            name: str,
            channels: List[str] = None,
            override: bool = False,
            filename: str = None,
            flags_file: str = None
    ) -> BotScraper:
        bot = BotScraper(
            name=name,
            api_id=self.api_id,
            api_hash=self.api_hash,
            filename=filename,
            flags_file=flags_file,
            channels=channels,
            override_mode=override
        )
        self.bots[name] = bot
        return bot

    async def start_bot(self, name: str):
        bot = self.bots.get(name)
        if not bot:
            print(f"❌ Bot {name} not found")
            return
        async with bot.client:
            await bot.start()
            await bot.run()

    async def start_all(self):
        tasks = [self.start_bot(name) for name in self.bots.keys()]
        await asyncio.gather(*tasks)


# -------------------- Console Listener --------------------
async def console_listener(manager: BotManager):
    """Listen for Python console input commands in a clean dictionary-based way"""

    # --- Command handlers ---
    async def cmd_kill(args):
        if not args:
            print("❌ Usage: /kill <botname>")
            return
        botname = args[0]
        bot = manager.bots.get(botname)
        if bot:
            print(f"🛑 Killing bot {botname}...")
            await bot.client.disconnect()
            manager.bots.pop(botname, None)
        else:
            print(f"❌ Bot {botname} not found")

    async def cmd_killall(args):
        print("🛑 Killing all bots...")
        for bot in list(manager.bots.values()):
            await bot.client.disconnect()
        manager.bots.clear()

    async def cmd_list(args):
        print("📋 Active bots:", list(manager.bots.keys()))

    async def cmd_exit(args):
        print("⚡ Exiting program...")
        # Disconnect all bots
        for bot in list(manager.bots.values()):
            await bot.client.disconnect()
        manager.bots.clear()
        # Stop the loop by cancelling all tasks
        for task in asyncio.all_tasks():
            if task is not asyncio.current_task():
                task.cancel()

    # --- Command dictionary ---
    commands = {
        "/kill": cmd_kill,
        "/killall": cmd_killall,
        "/list": cmd_list,
        "/exit": cmd_exit
    }

    while True:
        try:
            raw = await asyncio.to_thread(input, "> ")
        except (KeyboardInterrupt, asyncio.CancelledError):
            break  # exit gracefully

        parts = raw.strip().split()
        if not parts:
            continue
        cmd, args = parts[0], parts[1:]
        handler = commands.get(cmd)
        if handler:
            await handler(args)
        else:
            print("❌ Unknown command. Available: /kill <botname>, /killall, /list, /exit")


# ---------- Example usage ----------
if __name__ == "__main__":
    load_dotenv()
    api_id = int(os.getenv("TG_API_ID"))
    api_hash = os.getenv("TG_API_HASH")

    manager = BotManager(api_id, api_hash)

    '''bot1 = manager.create_bot(
        "news_bot",
        ["t.me/testdemoOS", "t.me/uzuwyt", "t.me/asdferty", "t.me/indianexpress", "t.me/bsindiaofficial", "t.me/DNAindia", "t.me/MeghUpdates", "t.me/ThePrintIndia", "t.me/TelanganaToday", "https://t.me/TheLogicalIndianOfficial"],
        override=False,
        filename="bot_test.json",
        flags_file="bot_test_flags.json",
    )'''

    bot2 = manager.create_bot(
        "demo_bot",
        ["t.me/testdemoOS"],
        override=False,
        filename="SIH_test.json",
        flags_file="SIH_test_flags.json"
    )


    async def main():
        try:
            await asyncio.gather(
                manager.start_all(),
                console_listener(manager)
            )
        except (KeyboardInterrupt, asyncio.CancelledError):
            print("\n⚡ Program interrupted. Disconnecting all bots...")
            for bot in list(manager.bots.values()):
                await bot.client.disconnect()
            manager.bots.clear()


    asyncio.run(main())

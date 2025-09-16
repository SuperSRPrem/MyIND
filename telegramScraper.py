import os
from dotenv import load_dotenv
from telethon import TelegramClient

load_dotenv()
api_id = int(os.getenv("TG_API_ID"))
api_hash = os.getenv("TG_API_HASH")

client = TelegramClient("mysession", api_id, api_hash)


async def main():
    # Check if client is authorized
    if await client.is_user_authorized():
        me = await client.get_me()
        print(f"✅ Session active. Logged in as: {me.username or me.first_name}")

        # Fetch recent 5 posts from IndianExpress
        channel = "indianexpress"
        msgs = await client.get_messages(channel, limit=5)

        print("\n📌 Latest 5 posts from IndianExpress:")
        for m in msgs:
            text = m.text or "[No text content]"
            print(f"[{m.id}] {m.date} → {text[:120]}")  # first 120 chars
    else:
        print("❌ Session not active. Please log in again.")


with client:
    client.loop.run_until_complete(main())

import asyncio
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from telegramBotScraper import BotManager, console_listener
import aiohttp

# -------------------- Load environment --------------------
load_dotenv()
API_KEY = os.getenv("GEO_API_KEY")  # LocationIQ key
TG_API_ID = int(os.getenv("TG_API_ID"))
TG_API_HASH = os.getenv("TG_API_HASH")

BOT_JSON_FILE = "SIH_test.json"
GEOTAGGED_FILE = "geotagged_SIH_test.json"

category_queue = asyncio.Queue()
geotag_queue = asyncio.Queue()
shutdown_event = asyncio.Event()  # signal to gracefully stop workers


# -------------------- Bot hooks --------------------
async def push_new_messages():
    processed_ids = set()
    while not shutdown_event.is_set():
        if Path(BOT_JSON_FILE).exists():
            try:
                with open(BOT_JSON_FILE, "r", encoding="utf-8") as f:
                    messages = json.load(f)
            except json.JSONDecodeError:
                await asyncio.sleep(0.5)
                continue

            for msg in messages:
                channel_id = msg.get("channel_id") or msg.get("channel") or "unknown"
                msg_id = (channel_id, msg["id"])
                if msg_id in processed_ids:
                    continue
                processed_ids.add(msg_id)

                msg["channel_id"] = channel_id
                await category_queue.put(msg)

        await asyncio.sleep(0.5)


# -------------------- Category + Location Worker --------------------
async def category_worker():
    while not shutdown_event.is_set():
        msg = await category_queue.get()
        text = msg.get("text", "").strip()

        # Expecting format: "News content | Category | Location"
        if "|" in text:
            parts = [p.strip() for p in text.split("|")]
            if len(parts) == 3:
                msg["description"], category, location = parts
            elif len(parts) == 2:
                msg["description"], category = parts
                location = None
            else:
                msg["description"] = text
                category, location = "unknown", None
        else:
            msg["description"] = text
            category, location = "unknown", None

        msg["category"] = category
        msg["location"] = location
        print(f"📝 Category/Location for {msg['id']}: {category}, {location}")
        await geotag_queue.put(msg)
        category_queue.task_done()


# -------------------- Geotag Worker --------------------
async def geocode_location(location_name):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://us1.locationiq.com/v1/search.php",
                params={"key": API_KEY, "q": location_name, "format": "json"},
                timeout=10
            ) as resp:
                data = await resp.json()
                if isinstance(data, list) and data:
                    return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception as e:
        print(f"❌ Geocoding failed for {location_name}: {e}")
    return None, None


async def geotag_worker():
    geotagged_news = []

    # Load already saved entries if file exists
    if Path(GEOTAGGED_FILE).exists():
        try:
            with open(GEOTAGGED_FILE, "r", encoding="utf-8") as f:
                geotagged_news = json.load(f)
        except Exception:
            geotagged_news = []

    while not shutdown_event.is_set():
        msg = await geotag_queue.get()
        lat, lon = None, None

        if msg.get("location"):
            lat, lon = await geocode_location(msg["location"])
            await asyncio.sleep(1)  # prevent rate-limiting

        # Build final enriched object
        enriched_msg = {
            "id": msg.get("id"),
            "title": msg.get("title", msg.get("description", "")),
            "category": msg.get("category"),
            "location": msg.get("location"),
            "latitude": lat,
            "longitude": lon,
            "source": msg.get("source", "unknown"),
            "description": msg.get("description"),
            "date_published": msg.get("date_published", "")
        }

        geotagged_news.append(enriched_msg)
        print(f"📍 Geotagged message {msg['id']} at {msg.get('location')}")

        # Save with append (retain old values)
        with open(GEOTAGGED_FILE, "w", encoding="utf-8") as f:
            json.dump(geotagged_news, f, indent=2, ensure_ascii=False)

        geotag_queue.task_done()


# -------------------- Main Launcher --------------------
async def main():
    manager = BotManager(TG_API_ID, TG_API_HASH)
    bot = manager.create_bot(
        "demo_bot",
        ["https://t.me/SIHttest"],
        override=False,
        filename=BOT_JSON_FILE,
        flags_file="SIH_test_flags.json"
    )

    try:
        await asyncio.gather(
            manager.start_all(),
            console_listener(manager),
            push_new_messages(),
            category_worker(),
            geotag_worker()
        )
    except (KeyboardInterrupt, asyncio.CancelledError):
        print("\n⚡ Shutting down...")
        shutdown_event.set()
        for bot in list(manager.bots.values()):
            await bot.client.disconnect()
        manager.bots.clear()


if __name__ == "__main__":
    asyncio.run(main())

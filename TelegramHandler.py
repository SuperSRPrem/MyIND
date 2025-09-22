import asyncio
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from telegramBotScraper import BotManager, console_listener
import spacy
import aiohttp

# -------------------- Load environment --------------------
load_dotenv()
API_KEY = os.getenv("GEO_API_KEY")  # LocationIQ key
TG_API_ID = int(os.getenv("TG_API_ID"))
TG_API_HASH = os.getenv("TG_API_HASH")

BOT_JSON_FILE = "SIH_test.json"
GEOTAGGED_FILE = "geotagged_SIH_test.json"

nlp = spacy.load("en_core_web_sm")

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
                # Make sure 'channel_id' exists
                channel_id = msg.get("channel_id") or msg.get("channel") or "unknown"
                msg_id = (channel_id, msg["id"])
                if msg_id in processed_ids:
                    continue
                processed_ids.add(msg_id)
                # Normalize message dict
                msg["channel_id"] = channel_id
                await category_queue.put(msg)

        await asyncio.sleep(0.5)


# -------------------- Category Worker --------------------
async def category_worker():
    while not shutdown_event.is_set():
        msg = await category_queue.get()
        text = msg.get("text", "").strip()
        if not text:
            category = "unknown"
        elif "|" in text:
            main_text, category = text.rsplit("|", 1)
            msg["text"] = main_text.strip()
            category = category.strip()
        else:
            words = text.split()
            if len(words) == 1:
                msg["text"] = words[0]
                category = "unknown"
            else:
                msg["text"] = " ".join(words[:-1])
                category = words[-1]

        msg["category"] = category
        print(f"📝 Category assigned for {msg['id']}: {category}")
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


def extract_locations(text):
    doc = nlp(text)
    return [ent.text for ent in doc.ents if ent.label_ in ["GPE", "LOC"]]


async def geotag_worker(batch_size: int = 5):
    geotagged_news = []
    while not shutdown_event.is_set():
        msg = await geotag_queue.get()
        locations = extract_locations(msg["text"])
        lat, lon = None, None
        location_name = None

        if locations:
            location_name = ", ".join(locations)
            lat, lon = await geocode_location(location_name)
            await asyncio.sleep(1)  # prevent rate-limiting

        msg["geotagged"] = {"locations": location_name, "latitude": lat, "longitude": lon} if lat and lon else None
        geotagged_news.append(msg)
        print(f"📍 Geotagged message {msg['id']} at {location_name}")

        # Batch save every batch_size messages
        if len(geotagged_news) >= batch_size:
            with open(GEOTAGGED_FILE, "w", encoding="utf-8") as f:
                json.dump(geotagged_news, f, indent=2, ensure_ascii=False)

        geotag_queue.task_done()


# -------------------- Main Launcher --------------------
async def main():
    manager = BotManager(TG_API_ID, TG_API_HASH)
    bot = manager.create_bot(
        "demo_bot",
        ["t.me/testdemoOS"],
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
        shutdown_event.set()  # signal all loops to stop
        for bot in list(manager.bots.values()):
            await bot.client.disconnect()
        manager.bots.clear()


if __name__ == "__main__":
    asyncio.run(main())

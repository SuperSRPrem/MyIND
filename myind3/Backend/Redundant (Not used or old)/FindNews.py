
import requests
from bs4 import BeautifulSoup
import spacy
import time

import json


# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except:
    import subprocess

    subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"])
    nlp = spacy.load("en_core_web_sm")


def fetch_headlines(url, selector):
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        r = requests.get(url, headers=headers, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, 'html.parser')
        return [item.get_text(strip=True) for item in soup.select(selector) if item.get_text(strip=True)]
    except Exception as e:
        print(f"Error: {e}")
        return []


def extract_locations(headlines):
    with_location = []
    without_location = []
    for headline in headlines:
        doc = nlp(headline)
        locs = [ent.text for ent in doc.ents if ent.label_ == "GPE"]
        if locs:
            for loc in locs:
                with_location.append((headline, loc))
        else:
            without_location.append(headline)
    return with_location, without_location


def geocode_location(place):
    url = "https://nominatim.openstreetmap.org/search"
    params = {'q': place, 'format': 'json'}
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    try:
        r = requests.get(url, params=params, headers=headers, timeout=10)
        if not r.text.strip() or r.status_code != 200:
            return None, None
        data = r.json()
        if data:
            return data[0]['lat'], data[0]['lon']
        else:
            return None, None
    except Exception:
        return None, None


def main():
    sources = [
    ("Politics", "https://www.thehindu.com/news/national/politics/"),
    ("Sports", "https://www.thehindu.com/sport/"),
    ("Cities", "https://www.thehindu.com/news/cities/"),
    ("India", "https://www.thehindu.com/news/national/"),
    ]

    selector = "h3.title a"
    

    # print("Extracting locations...")
    # with_location, without_location = extract_locations(headlines)
    # print(f"Found {len(with_location)} headlines with locations")
    # print(f"Found {len(without_location)} headlines without locations")

    print("Geocoding and saving to geo_news.json...")
    geo_items = []

    for category, url in sources:
        print(f"\nFetching headlines for category: {category}")
        headlines = fetch_headlines(url, "h3.title a")
        print(f"Fetched {len(headlines)} headlines for {category}")

        with_location, without_location = extract_locations(headlines)
        print(f"→ {len(with_location)} with locations, {len(without_location)} without")

        for headline, place in with_location:
            lat, lon = geocode_location(place)
            if lat and lon:
                geo_items.append({
                    "title": headline,
                    "place": place,
                    "lat": float(lat),
                    "lon": float(lon),
                    "category": category
                })
                print(f"{category} | {headline} | {place} | {lat}, {lon}")
            else:
                print(f"{category} | {headline} | {place} | Could not geocode")
            time.sleep(1.2)


    with open('/home/prem/Hackathon/SIH_2025/geo_news.json', 'w', encoding='utf-8') as f:
        json.dump(geo_items, f, ensure_ascii=False, indent=2)

        print("\n Saved all results to geo_news.json")



if __name__ == "__main__":
    main()
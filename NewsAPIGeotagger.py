import json
import requests
import spacy
from time import sleep


class Geotagger:
    def __init__(self, news_file, api_key, output_file="geotagged_news.json", text_keys=None):
        self.news_file = news_file
        self.output_file = output_file
        self.api_key = api_key
        self.geocode_url = "https://us1.locationiq.com/v1/search.php"
        self.nlp = spacy.load("en_core_web_sm")
        self.news_data = self._load_news()
        self.geotagged_news = []
        self.text_keys = text_keys or ["title", "description", "text"]  # default keys

    # --- Load JSON ---
    def _load_news(self):
        with open(self.news_file, "r", encoding="utf-8") as f:
            return json.load(f)

    # --- Geocode a location string ---
    def geocode_location(self, location_name):
        params = {
            "key": self.api_key,
            "q": location_name,
            "format": "json"
        }
        try:
            response = requests.get(self.geocode_url, params=params)
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                return float(data[0]["lat"]), float(data[0]["lon"])
        except Exception as e:
            print(f"Geocoding failed for {location_name}: {e}")
        return None, None

    # --- Extract locations using spaCy ---
    def extract_locations(self, text):
        doc = self.nlp(text)
        return [ent.text for ent in doc.ents if ent.label_ in ["GPE", "LOC"]]

    # --- Geotag a single news item ---
    def geotag_item(self, item):
        # Combine all available text keys
        text = " ".join(str(item.get(k, "")) for k in self.text_keys)

        # Extract locations using spaCy
        locations = self.extract_locations(text)

        lat, lon = None, None
        location_name = None  # store the joined location name(s)

        if locations:
            location_name = ", ".join(locations)  # the actual names found
            lat, lon = self.geocode_location(location_name)
            sleep(1)

        # Save both the coordinates AND the extracted names
        item["geotagged"] = {
            "locations": location_name,
            "latitude": lat,
            "longitude": lon
        } if lat and lon else None

        return item

    # --- Geotag all news ---
    def geotag_all(self):
        for item in self.news_data:
            self.geotagged_news.append(self.geotag_item(item))
        return self.geotagged_news

    # --- Save geotagged news ---
    def save(self):
        with open(self.output_file, "w", encoding="utf-8") as f:
            json.dump(self.geotagged_news, f, indent=2, ensure_ascii=False)
        print(f"✅ Geotagged news saved to '{self.output_file}'")


# --- USAGE ---
if __name__ == "__main__":
    API_KEY = "pk.544471d5412af56a2bebb7bb734bbbbc"
    news_file = "telegram_news.json"
    output_file = "geotagged_telegram_news.json"
    # Specify which keys may contain text
    text_keys = ["title", "text", "summary"]

    geotagger = Geotagger(news_file, API_KEY, text_keys=text_keys, output_file="geotagged_telegram_news.json")
    geotagger.geotag_all()
    geotagger.save()

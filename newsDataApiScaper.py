import requests
import json
from typing import List, Dict
import time

class NewsDataScraper:
    def __init__(self, api_key: str, country: str = "in", language: str = "en"):
        self.api_key = api_key
        self.url = "https://newsdata.io/api/1/latest"
        self.country = country
        self.language = language

    def fetch_news(self, query: str = None) -> List[Dict]:
        """Fetch news articles from NewsData API with optional query in title"""
        params = {
            "apikey": self.api_key,
            "country": self.country,
            "language": self.language,
        }
        if query:
            params["qInTitle"] = query

        try:
            resp = requests.get(self.url, params=params)
            resp.raise_for_status()
            data = resp.json()
            return data.get("results", [])
        except requests.exceptions.RequestException as e:
            print("Request failed:", e)
            return []

    def normalize(self, articles: List[Dict]) -> List[Dict]:
        """Clean and normalize article info"""
        return [
            {
                "title": a.get("title"),
                "category": a.get("category"),
                "date": a.get("pubDate"),
                "url": a.get("link"),
            }
            for a in articles
        ]

    def save_to_file(self, articles: List[Dict], filename: str):
        """Save articles to a JSON file"""
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(articles, f, indent=2, ensure_ascii=False)
        print(f"✅ Saved {len(articles)} articles to {filename}")


# Example usage
import os
from dotenv import load_dotenv

load_dotenv()
api_id = os.getenv("NEWS_API_P")

if __name__ == "__main__":
    scraper = NewsDataScraper(api_key=api_id)

    terms = [
        "Politics",
        "Weather",
        "Crime",
        "Accidents",
        "Disasters",
        "Health",
        "Society",
        "Sports",
        "Technology",
        "Culture"
    ]

    filename = "newsapi_news.json"

    for term in terms:
        time.sleep(5)
        raw_articles = scraper.fetch_news(query=term)
        cleaned_articles = scraper.normalize(raw_articles)

        for article in cleaned_articles:
            article["search_term"] = term

        # Step 1: Load existing
        if os.path.exists(filename):
            with open(filename, "r", encoding="utf-8") as f:
                existing = json.load(f)
        else:
            existing = []

        # Step 2: Append new
        existing.extend(cleaned_articles)

        # Step 3: Save back
        scraper.save_to_file(existing, filename)

        time.sleep(1.2)

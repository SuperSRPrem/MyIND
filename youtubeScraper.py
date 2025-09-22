import json
import re
from typing import List, Dict
from youtubesearchpython import VideosSearch
import os


class YouTubeNewsScraper:
    trusted_channels = [
        "NDTV", "India Today", "CNN", "BBC", "Aaj Tak", "ABP", "WION",
        "Hindustan Times", "The Hindu", "Times Now"
    ]

    def __init__(self, max_age_days: int = 7):
        self.max_age_days = max_age_days

    # --- FILTERS ---
    @staticmethod
    def no_shorts(video: Dict) -> bool:
        return "/shorts/" not in video.get('url', '') and "shorts" not in video.get('title', '').lower()

    @classmethod
    def is_trusted_channel(cls, video: Dict) -> bool:
        return any(trusted.lower() in video.get('uploader', '').lower() for trusted in cls.trusted_channels)

    @staticmethod
    def has_valid_view_count(video: Dict) -> bool:
        try:
            return YouTubeNewsScraper.parse_view_count(video.get('views', '0')) is not None
        except:
            return False

    @staticmethod
    def is_ascii(video: Dict) -> bool:
        title = str(video.get('title', ''))
        return all(ord(char) < 128 for char in title)

    def published_within_days(self, video: Dict) -> bool:
        published = video.get("published", "")
        if not published:
            return False

        match = re.match(r"(\d+)\s+(\w+)\s+ago", published.lower())
        if not match:
            return False

        value, unit = int(match.group(1)), match.group(2)
        minutes = 0
        if "minute" in unit:
            minutes = value
        elif "hour" in unit:
            minutes = value * 60
        elif "day" in unit:
            minutes = value * 1440
        elif "week" in unit:
            minutes = value * 10080
        else:
            return False

        return minutes <= (self.max_age_days * 1440)

    @staticmethod
    def parse_view_count(view_str: str) -> int:
        if not view_str:
            return 0
        view_str = view_str.lower().replace(" views", "").strip()
        try:
            if "k" in view_str:
                return int(float(view_str.replace("k", "")) * 1_000)
            elif "m" in view_str:
                return int(float(view_str.replace("m", "")) * 1_000_000)
            elif "b" in view_str:
                return int(float(view_str.replace("b", "")) * 1_000_000_000)
            else:
                return int(view_str.replace(",", ""))
        except ValueError:
            return 0

    def passes_all_filters(self, video: Dict) -> bool:
        filters = [
            self.no_shorts,
            self.is_trusted_channel,
            #self.has_valid_view_count,
            #self.is_ascii,
            self.published_within_days
        ]
        return all(f(video) for f in filters)

    # --- FETCH VIDEOS ---
    def fetch_videos(self, queries: List[str], limit: int = 200) -> Dict[str, List[Dict]]:
        grouped_results = {}

        for query in queries:
            print(f"\n🔍 Searching: {query}")
            videos_search = VideosSearch(query, limit=limit)
            results = videos_search.result().get("result", [])
            group = []

            for result in results:
                video = {
                    "title": result.get("title", ""),
                    "uploader": result.get("channel", {}).get("name", ""),
                    "views": result.get("viewCount", {}).get("text", "0"),
                    "duration": result.get("duration", ""),
                    "url": result.get("link", ""),
                    "published": result.get("publishedTime", "")
                }

                if not self.passes_all_filters(video):
                    continue

                video["parsed_views"] = self.parse_view_count(video["views"])
                group.append(video)

            group.sort(key=lambda x: x["parsed_views"], reverse=True)
            grouped_results[query] = group

        return grouped_results

    # --- NORMALIZE & SAVE ---
    @staticmethod
    def normalize(videos: List[Dict]) -> List[Dict]:
        return [
            {
                "title": v.get("title"),
                "uploader": v.get("uploader"),
                "views": v.get("parsed_views"),
                "duration": v.get("duration"),
                "url": v.get("url"),
                "published": v.get("published")
            }
            for v in videos
        ]

    @staticmethod
    def save_to_file(videos: List[Dict], filename: str):
        # Load existing videos
        if os.path.exists(filename):
            with open(filename, "r", encoding="utf-8") as f:
                try:
                    existing_videos = json.load(f)
                except json.JSONDecodeError:
                    existing_videos = []
        else:
            existing_videos = []

        # Build a set of existing URLs for quick comparison
        existing_urls = {v["url"] for v in existing_videos}

        # Filter only new videos
        new_videos = [v for v in videos if v["url"] not in existing_urls]

        # Append new videos to existing list
        all_videos = existing_videos + new_videos

        # Save everything back
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(all_videos, f, indent=2, ensure_ascii=False)

        print(f"✅ Added {len(new_videos)} new videos, total {len(all_videos)} in {filename}")


# --- EXAMPLE USAGE ---
if __name__ == "__main__":
    scraper = YouTubeNewsScraper(max_age_days=7)

    prefix = "India News"
    suffix = "2025"
    terms = ["murder","kidnapping"]
    queries = [f"{prefix} {term} {suffix}" for term in terms]

    grouped_videos = scraper.fetch_videos(queries, limit=200)

    # Flatten and normalize all videos
    all_videos = []
    for q, vids in grouped_videos.items():
        for v in vids:
            v["search_term"] = q
        all_videos.extend(vids)

    filename = "youtube_news.json"
    normalized = scraper.normalize(all_videos)
    scraper.save_to_file(normalized, filename)

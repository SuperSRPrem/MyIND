import requests
from bs4 import BeautifulSoup
from feedgen.feed import FeedGenerator
from datetime import datetime

# Step 1: Scrape NDTV Chennai News
url = "https://www.ndtv.com/chennai-news"
response = requests.get(url)
soup = BeautifulSoup(response.text, "html.parser")

# Step 2: Extract news items (headline + link)
news_items = []
for article in soup.select(".news_Itm"):  # NDTV uses this class for news items
    title_tag = article.select_one(".newsHdng a")
    if title_tag:
        title = title_tag.get_text(strip=True)
        link = title_tag["href"]
        news_items.append({"title": title, "link": link})
    if len(news_items) >= 10:  # limit to latest 10 news
        break

# Step 3: Generate RSS feed
fg = FeedGenerator()
fg.title("NDTV Chennai News Feed")
fg.link(href=url, rel="alternate")
fg.description("Latest news from NDTV Chennai")

from datetime import datetime, timezone

fg.lastBuildDate(datetime.now(timezone.utc))

for idx, item in enumerate(news_items, start=1):
    fe = fg.add_entry()
    fe.id(str(idx))
    fe.title(item["title"])
    fe.link(href=item["link"])
    fe.pubDate(datetime.now(timezone.utc))
    fe.description(item["title"])


# Step 4: Print RSS feed as XML
rss_xml = fg.rss_str(pretty=True)
print(rss_xml.decode("utf-8"))

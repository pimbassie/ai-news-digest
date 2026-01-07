import feedparser
import requests

channel_id = "UCP7jMXSY2xbc3KCAE0MHQ-A" # DeepMind
url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

print(f"Fetching {url} with UA...")
try:
    resp = requests.get(url, headers=headers)
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        feed = feedparser.parse(resp.content)
        print(f"Entries: {len(feed.entries)}")
        if feed.entries:
            print(f"First: {feed.entries[0].title}")
    else:
        print(f"Content: {resp.text[:200]}")
except Exception as e:
    print(f"Error: {e}")

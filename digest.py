import os
import re
import sqlite3
import hashlib
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import argparse
from typing import List, Optional
import requests
from urllib.parse import urljoin

import feedparser
import yaml
from dateutil import parser as dateparser
from bs4 import BeautifulSoup

try:
    from zoneinfo import ZoneInfo
except ImportError:
    from backports.zoneinfo import ZoneInfo


# =====================
# Config
# =====================
DB_PATH = os.getenv("DB_PATH", "data/digest.sqlite3")
FEEDS_PATH = os.getenv("FEEDS_PATH", "feeds.yml")
VIDEOS_PATH = os.getenv("VIDEOS_PATH", "videos.yml")


DAYS_BACK = int(os.getenv("DAYS_BACK", "7"))
MAX_ITEMS = int(os.getenv("MAX_ITEMS", "12"))

EMAIL_SUBJECT = os.getenv("EMAIL_SUBJECT", "Weekly AI News Digest")


# =====================
# Data model
# =====================
@dataclass
class Item:
    title: str
    url: str
    source: str
    published_at: datetime
    summary: str = ""
    image_url: str = ""
    color_bg: str = "#667eea"  # default purple
    domain: str = ""  # actual website domain extracted from URL
    placeholder_index: int = 1  # which AI placeholder image to use (1-6)


@dataclass
class Video:
    title: str
    url: str
    channel_name: str
    published_at: datetime
    thumbnail_url: str
    video_id: str
    summary: str = ""





def generate_color_from_url(url: str) -> str:
    """Generate a consistent color (hex) from a URL hash."""
    hash_obj = hashlib.md5(url.encode())
    hash_hex = hash_obj.hexdigest()[:6]
    return f"#{hash_hex}"


def generate_placeholder_index(url: str, num_images: int = 6) -> int:
    """Generate a consistent placeholder image index (1-based) from a URL hash."""
    hash_obj = hashlib.md5(url.encode())
    return (int(hash_obj.hexdigest()[:8], 16) % num_images) + 1


# =====================
# Database
# =====================
def ensure_db() -> None:
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS seen (
                url TEXT PRIMARY KEY,
                first_seen_at TEXT NOT NULL
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS runs (
                run_at TEXT NOT NULL,
                items_sent INTEGER NOT NULL
            )
            """
        )
        con.commit()


def is_seen(url: str, con: sqlite3.Connection) -> bool:
    cur = con.execute("SELECT 1 FROM seen WHERE url = ? LIMIT 1", (url,))
    return cur.fetchone() is not None


def mark_seen(url: str, con: sqlite3.Connection) -> None:
    con.execute(
        "INSERT OR IGNORE INTO seen(url, first_seen_at) VALUES (?, ?)",
        (url, datetime.now(timezone.utc).isoformat()),
    )


# =====================
# Feeds
# =====================
def load_feeds() -> List[dict]:
    if not os.path.exists(FEEDS_PATH):
        raise FileNotFoundError(f"feeds file not found: {FEEDS_PATH}")

    with open(FEEDS_PATH, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    feeds = data.get("feeds", [])
    if not feeds:
        raise ValueError("No feeds found in feeds.yml")

    return feeds


def parse_published(entry) -> Optional[datetime]:
    for key in ("published", "updated", "created"):
        if key in entry and entry[key]:
            try:
                dt = dateparser.parse(entry[key])
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.astimezone(timezone.utc)
            except Exception:
                pass
    return None


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def strip_html_tags(text: str) -> str:
    """Remove HTML tags from text, keeping only plain content."""
    if not text:
        return ""
    # Remove script and style tags
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
    # Remove all other HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    # Decode HTML entities (& should come last to avoid double-decoding)
    text = text.replace('&quot;', '"').replace('&#39;', "'")
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&lt;', '<').replace('&gt;', '>')
    text = text.replace('&amp;', '&')  # Do this last
    
    # Remove HN metadata patterns
    # Pattern: everything starting from "Article URL:" up to and including "Points: X # Comments: Y"
    text = re.sub(r'Article URL:.*?Points:\s*\d+\s*#\s*Comments:\s*\d+\s*', '', text, flags=re.DOTALL)
    
    return normalize_whitespace(text)


def fetch_image_from_article(url: str, timeout: int = 5) -> str:
    """
    Fetch and extract an image from the article's actual webpage.
    This is a fallback when RSS doesn't provide image metadata.
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, timeout=timeout, headers=headers, allow_redirects=True)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Priority 1: Open Graph image (most reliable for articles)
        og_image = soup.find('meta', property='og:image')
        if og_image and og_image.get('content'):
            return og_image.get('content')
        
        # Priority 2: Twitter card image
        twitter_image = soup.find('meta', attrs={'name': 'twitter:image'})
        if twitter_image and twitter_image.get('content'):
            return twitter_image.get('content')
        
        # Priority 3: First meaningful image in article content
        # Look for images in common article containers
        article = soup.find('article') or soup.find('main') or soup.find('div', class_=re.compile('content|post|article'))
        if article:
            img = article.find('img')
            if img and img.get('src'):
                img_url = img.get('src')
                return urljoin(url, img_url)
        
        # Priority 4: First img tag with reasonable size hint
        for img in soup.find_all('img'):
            src = img.get('src')
            if not src:
                continue
            # Skip small images (like logos, icons)
            width = img.get('width', '')
            height = img.get('height', '')
            try:
                if width and int(width) < 200:
                    continue
                if height and int(height) < 200:
                    continue
            except ValueError:
                pass
            
            return urljoin(url, src)
        
        # Priority 5: Any image in the page
        img = soup.find('img')
        if img and img.get('src'):
            return urljoin(url, img.get('src'))
            
    except Exception as e:
        # Silently fail - RSS image or no image is acceptable
        pass
    
    return ""


def fetch_items(fetch_from_page: bool = True) -> List[Item]:
    """Fetch items from configured feeds.

    If `fetch_from_page` is False the function will skip fetching images
    by scraping the article page (faster for web UI requests).
    """
    feeds = load_feeds()
    cutoff = datetime.now(timezone.utc) - timedelta(days=DAYS_BACK)
    items: List[Item] = []

    for feed in feeds:
        name = feed.get("name", "Unknown")
        url = feed.get("url")
        if not url:
            continue

        parsed = feedparser.parse(url)
        for entry in parsed.entries:
            link = entry.get("link") or entry.get("id")
            if not link:
                continue

            published = parse_published(entry) or datetime.now(timezone.utc)
            if published < cutoff:
                continue

            title = normalize_whitespace(entry.get("title", "Untitled"))
            
            # Extract summary/description and strip HTML
            summary = ""
            for key in ("summary", "description"):
                if key in entry and entry[key]:
                    summary = strip_html_tags(entry[key])
                    break
            # Truncate to 200 chars
            if len(summary) > 200:
                summary = summary[:197] + "..."
            
            # Extract image URL from various RSS sources
            image_url = ""
            # Try media:content namespace
            if "media_content" in entry:
                for media in entry.media_content:
                    if media.get("medium") == "image":
                        image_url = media.get("url", "")
                        break
            # Try media:thumbnail
            if not image_url and "media_thumbnail" in entry:
                for thumb in entry.media_thumbnail:
                    image_url = thumb.get("url", "")
                    if image_url:
                        break
            # Try image tag in summary/description
            if not image_url and ("summary" in entry or "description" in entry):
                content = entry.get("summary") or entry.get("description")
                img_match = re.search(r'<img[^>]+src=["\']?([^"\'>]+)', content or "")
                if img_match:
                    image_url = img_match.group(1)
            # Try enclosures
            if not image_url and "links" in entry:
                for link_item in entry.links:
                    if link_item.get("rel") == "enclosure" and "image" in link_item.get("type", ""):
                        image_url = link_item.get("href", "")
                        break
            
            # Fallback: optionally fetch from article page if no image found in RSS
            if not image_url:
                if fetch_from_page:
                    image_url = fetch_image_from_article(link)
                # still prefer enclosure links if present
                for link_item in entry.links:
                    if link_item.get("rel") == "enclosure" and "image" in link_item.get("type", ""):
                        image_url = link_item.get("href", "")
                        break
            
            # Extract domain from URL
            from urllib.parse import urlparse
            parsed_url = urlparse(link)
            domain = parsed_url.netloc.replace('www.', '')
            
            items.append(
                Item(
                    title=title,
                    url=link,
                    source=name,
                    published_at=published,
                    summary=summary,
                    image_url=image_url,
                    color_bg=generate_color_from_url(link),
                    domain=domain,
                    placeholder_index=generate_placeholder_index(link),
                )
            )

    items.sort(key=lambda x: x.published_at, reverse=True)
    return items


def fetch_videos() -> List[Video]:
    """Fetch videos from YouTube channels via RSS."""
    if not os.path.exists(VIDEOS_PATH):
        print(f"Videos config not found at {VIDEOS_PATH}")
        return []

    with open(VIDEOS_PATH, "r") as f:
        config = yaml.safe_load(f)

    if not config or "channels" not in config:
        return []

    videos = []
    
    # Calculate cutoff date
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=DAYS_BACK)

    for channel in config["channels"]:
        channel_name = channel["name"]
        channel_id = channel["id"]
        rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
        
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
            resp = requests.get(rss_url, headers=headers)
            if resp.status_code != 200:
                print(f"Error fetching channel {channel_name}: Status {resp.status_code}")
                continue

            feed = feedparser.parse(resp.content)
            for entry in feed.entries:
                try:
                    # Parse date
                    published = dateparser.parse(entry.published)
                    if published.tzinfo is None:
                        published = published.replace(tzinfo=timezone.utc)
                    
                    if published < cutoff_date:
                        continue
                        
                    # Extract video ID
                    video_id = entry.yt_videoid
                    
                    # Thumbnail
                    thumbnail_url = f"https://i.ytimg.com/vi/{video_id}/mqdefault.jpg"
                    if 'media_thumbnail' in entry:
                         thumbnail_url = entry.media_thumbnail[0]['url']
                    
                    videos.append(Video(
                        title=entry.title,
                        url=entry.link,
                        channel_name=channel_name,
                        published_at=published,
                        thumbnail_url=thumbnail_url,
                        video_id=video_id,
                        summary=entry.summary if 'summary' in entry else ""
                    ))
                except Exception as e:
                    print(f"Error parsing video entry in {channel_name}: {e}")
                    continue
        except Exception as e:
            print(f"Error fetching channel {channel_name}: {e}")

    videos.sort(key=lambda x: x.published_at, reverse=True)
    return videos


# =====================
# Digest
# =====================
def dedupe_new(items: List[Item]) -> List[Item]:
    ensure_db()
    new_items: List[Item] = []

    with sqlite3.connect(DB_PATH) as con:
        for item in items:
            if is_seen(item.url, con):
                continue
            new_items.append(item)
            mark_seen(item.url, con)
        con.commit()

    return new_items


def to_markdown(items: List[Item]) -> str:
    lines = [
        "# Weekly AI News Digest",
        "",
        f"Periode: laatste {DAYS_BACK} dagen",
        "",
    ]

    for item in items:
        date_str = item.published_at.strftime("%Y-%m-%d")
        lines.append(
            f"- **{item.title}** ({item.source}, {date_str})  \n  {item.url}"
        )

    if not items:
        lines.append("Geen nieuwe items deze week.")

    lines.append("")
    return "\n".join(lines)


# Email sending removed — this script now generates the digest and prints/saves it locally.


# =====================
# Schedule guard
# =====================
def amsterdam_0900_guard() -> bool:
    tz = ZoneInfo("Europe/Amsterdam")
    now = datetime.now(tz)
    return now.weekday() == 0 and now.hour == 9


# =====================
# Main
# =====================
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Forceer verzending (negeer Amsterdam 09:00 guard)")
    parser.add_argument("--dry-run", action="store_true", help="Doe een dry-run: geen e-mail verzenden, alleen tonen")
    args = parser.parse_args()

    # Voor lokaal testen kun je deze uitzetten of gebruik --force:
    if os.getenv("STRICT_AMS_0900", "1") == "1":
        if not args.force and not amsterdam_0900_guard():
            print("Niet maandag 09:00 (Europe/Amsterdam). Stop.")
            return

    items = fetch_items()
    new_items = dedupe_new(items)
    selected = new_items[:MAX_ITEMS]

    md = to_markdown(selected)
    if args.dry_run:
        print("--- DRY RUN: digest gegenereerd met onderwerp:")
        print(EMAIL_SUBJECT)
        print("--- body:\n")
        print(md)
    else:
        # Save digest locally instead of sending email
        os.makedirs(os.path.dirname(DB_PATH) or "data", exist_ok=True)
        out_path = os.path.join(os.path.dirname(DB_PATH) or "data", "last_digest.md")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"Digest opgeslagen naar: {out_path}")

    ensure_db()
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO runs(run_at, items_sent) VALUES (?, ?)",
            (datetime.now(timezone.utc).isoformat(), len(selected)),
        )
        con.commit()

    print(f"Digest gegeneerd met {len(selected)} items.")


if __name__ == "__main__":
    main()

import requests
from bs4 import BeautifulSoup

def test_scrape():
    url = "https://www.youtube.com/@GoogleDeepMind/videos?view=0&sort=p"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9"
    }
    
    print(f"Fetching {url}...")
    resp = requests.get(url, headers=headers)
    print(f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        # Check if we got useful content or just a consent page / skeleton
        if "var ytInitialData =" in resp.text:
            print("Found ytInitialData! (likely successful)")
            # Extracting JSON from this var is standard practice for YT scraping
        else:
            print("ytInitialData not found. Might be JS rendered or blocked.")
            print(resp.text[:500])

if __name__ == "__main__":
    test_scrape()

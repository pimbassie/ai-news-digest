import requests
import re

handles = {
    "Two Minute Papers": "https://www.youtube.com/@TwoMinutePapers",
    "Matt Wolfe": "https://www.youtube.com/@mreflow",
    "Matthew Berman": "https://www.youtube.com/@matthew_berman"
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

for name, url in handles.items():
    print(f"Fetching {name} ({url})...")
    try:
        resp = requests.get(url, headers=headers)
        if resp.status_code == 200:
            # Look for channelId in meta tags
            # <meta itemprop="channelId" content="UC...">
            match = re.search(r'itemprop="channelId" content="(UC[^"]+)"', resp.text)
            if match:
                print(f"  Found ID: {match.group(1)}")
            else:
                # patterns often change, try data-channel-id
                match2 = re.search(r'data-channel-id="(UC[^"]+)"', resp.text)
                if match2:
                     print(f"  Found ID (data): {match2.group(1)}")
                else:
                    # Try looking for externalId in JSON
                    match3 = re.search(r'"externalId":"(UC[^"]+)"', resp.text)
                    if match3:
                        print(f"  Found ID (json): {match3.group(1)}")
                    else:
                        print("  ID not found in page source.")
        else:
            print(f"  Failed: {resp.status_code}")
    except Exception as e:
        print(f"  Error: {e}")

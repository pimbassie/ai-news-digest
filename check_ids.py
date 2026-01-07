import requests

ids = {
    "Two Minute Papers": "UCLB0m_FFrzmoN2GgNnMmTEw",
    "Matt Wolfe": "UCg5__P8y4Fm_yXy0j1f81HQ",
    "Matthew Berman": "UCY1e737B_M3yFmQ269Wj3fA",
    "DeepMind": "UCP7jMXSY2xbc3KCAE0MHQ-A"
}

for name, cid in ids.items():
    url = f"https://www.youtube.com/channel/{cid}"
    print(f"Checking {name} ({cid})...")
    resp = requests.get(url)
    print(f"  Status: {resp.status_code}")

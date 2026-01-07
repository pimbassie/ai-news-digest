import requests

def get_top_videos():
    # Try a few instances in case one is down
    instances = [
        "https://inv.tux.pizza",
        "https://invidious.projectsegfau.lt",
        "https://vid.puffyan.us"
    ]
    
    query = "AI development"
    
    for instance in instances:
        try:
            url = f"{instance}/api/v1/search"
            params = {
                "q": query,
                "sort_by": "views",
                "type": "video",
                "date": "year" # Maybe restrict to last year to be relevant? User didn't specify. "Meest bekeken" usually implies all time, but "development of AI" is fast moving. Let's try all time first or maybe last year.
                # removing date limit for "most viewed" interpretation
            }
            print(f"Trying {instance}...")
            resp = requests.get(url, params=params, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                print(f"Success! Found {len(data)} videos.")
                for v in data[:3]:
                    print(f"- {v['title']} ({v['viewCount']} views)")
                return
            else:
                print(f"Failed: {resp.status_code}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    get_top_videos()

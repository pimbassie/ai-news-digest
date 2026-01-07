from digest import fetch_videos

print("Fetching videos from all channels in videos.yml...")
videos = fetch_videos()
print(f"Total videos fetched: {len(videos)}")

# Group by channel to see if all are working
channels = {}
for v in videos:
    channels[v.channel_name] = channels.get(v.channel_name, 0) + 1

print("\nVideos per channel:")
for name, count in channels.items():
    print(f"- {name}: {count}")

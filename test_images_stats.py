#!/usr/bin/env python3
"""Statistieken over afbeeldingsextractie."""

from digest import fetch_items

print("📊 Afbeeldingsextractie Statistieken\n")
print("=" * 60)

items = fetch_items()
with_image = sum(1 for item in items if item.image_url)
without_image = len(items) - with_image

print(f"Totaal artikelen: {len(items)}")
print(f"Met afbeelding: {with_image} ({with_image*100//len(items)}%)")
print(f"Zonder afbeelding: {without_image} ({without_image*100//len(items)}%)")

print("\n" + "=" * 60)
print("\n📸 Eerste 15 artikelen met afbeeldingsstatus:\n")

for i, item in enumerate(items[:15]):
    status = "✓" if item.image_url else "✗"
    print(f"{status} {i+1:2d}. {item.title[:55]:<55}")
    if item.image_url:
        # Toon alleen de domeinnaam van de afbeelding
        domain = item.image_url.split('/')[2] if len(item.image_url.split('/')) > 2 else item.image_url
        print(f"       └─ {domain}")

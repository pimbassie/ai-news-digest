#!/usr/bin/env python3
"""Test script om de afbeeldingen uit artikelen op te halen."""

from digest import fetch_items

print("Ophalen van artikelen met afbeeldingen...\n")

items = fetch_items()
print(f"Totaal {len(items)} artikelen opgehaald\n")

# Toon de eerste 10 artikelen
for i, item in enumerate(items[:10]):
    title = getattr(item, 'title', 'Geen titel')
    source = getattr(item, 'source', 'N/A')
    image_url = getattr(item, 'image_url', '')
    print(f"{i+1}. {str(title)[:60]}")
    print(f"   Bron: {source}")
    print(f"   Afbeelding: {image_url if image_url else 'GEEN AFBEELDING GEVONDEN'}")
    print()

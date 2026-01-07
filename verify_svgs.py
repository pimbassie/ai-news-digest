#!/usr/bin/env python3
import sys
sys.path.insert(0, '.')
from web import app

with app.test_client() as c:
    resp = c.get('/')
    html = resp.get_data(as_text=True)
    
    print("=== VERIFICATION RESULTS ===")
    
    # Check for gear SVG
    if '<svg' in html and 'gear' in html.lower():
        print("✓ Gear SVG found in HTML")
    else:
        print("✗ Gear SVG NOT found")
    
    # Check for AI placeholder in SVG
    if 'AI' in html and 'radialGradient' in html:
        print("✓ AI placeholder SVG found in HTML")
    else:
        print("✗ AI placeholder NOT found")
    
    # Check background color
    if '#0f172a' in html:
        print("✓ Dark background color (#0f172a) found")
    else:
        print("✗ Dark background NOT found")
    
    # Check for emoji removal
    emoji_count = html.count('📰')
    if emoji_count == 0:
        print("✓ Emoji removed (replaced with SVG)")
    else:
        print(f"✗ Found {emoji_count} emoji instances - still present")
    
    # Check for container z-index
    if 'z-index: 10' in html or 'z-index:10' in html:
        print("✓ Container has correct z-index")
    else:
        print("✗ Container z-index not found")
    
    # Count SVG elements
    svg_count = html.count('<svg')
    print(f"\nTotal <svg> elements: {svg_count}")
    
    # Look for gear-background
    if 'gear-background' in html:
        print("✓ gear-background div found")
        idx = html.find('gear-background')
        print(f"  Location: character {idx}")
    else:
        print("✗ gear-background div NOT found")
    
    print("\n=== HTML LENGTH ===")
    print(f"Total HTML size: {len(html)} characters")

import sys
sys.path.insert(0, '.')
from web import app

with app.test_client() as client:
    response = client.get('/')
    html = response.get_data(as_text=True)
    
    # Check for dark theme colors
    checks = [
        ('#0f172a', 'Dark background'),
        ('#e2e8f0', 'Light text color'),
        ('#1e293b', 'Card background'),
        ('#3b82f6', 'Blue accent'),
    ]
    
    for color, desc in checks:
        if color in html:
            print(f'✓ {desc} ({color}) found')
        else:
            print(f'✗ {desc} ({color}) NOT found')
    
    # Show first style tag
    style_start = html.find('<style>')
    style_end = html.find('</style>')
    if style_start > -1 and style_end > -1:
        style_content = html[style_start:style_start+200]
        print(f'\nFirst 200 chars of style:\n{style_content}')

from digest import strip_html_tags, fetch_items

# Test strip_html_tags
test_html = '<p>Hello <a href="url">link</a></p>'
result = strip_html_tags(test_html)
print(f'HTML strip test: "{test_html}" -> "{result}"')

# Test fetch_items
items = fetch_items()
if items:
    item = items[0]
    print(f'\nFirst item:')
    print(f'  Title: {item.title}')
    print(f'  Summary: {item.summary[:100]}...' if len(item.summary) > 100 else f'  Summary: {item.summary}')
    print(f'  Image URL: {item.image_url}')

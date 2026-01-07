from digest import strip_html_tags

# Real HN example with actual content
test = '<p>I built LightningProx - access Claude without API keys. Article URL: <a href="https://example.com">https://example.com</a> Comments URL: <a href="https://hn.com">https://hn.com</a> Points: 123 # Comments: 45</p>'

result = strip_html_tags(test)
print(f'Input: {test[:80]}...')
print(f'Output: {result}')
print(f'Length: {len(result)}')

from digest import strip_html_tags

# Test with actual HN summary
test_html = '<p>Article URL: <a href="https://marginalrevolution.com/">https://marginalrevolution.com/</a> Comments URL: <a href="https://news.ycombinator.com/">https://news.ycombinator.com/</a> Points: 1 # Comments: 0</p>'

result = strip_html_tags(test_html)
print("Input HTML:")
print(test_html)
print("\nOutput (stripped):")
print(result)
print("\nResult length:", len(result))

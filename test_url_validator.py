
from scanner.url_validator import is_safe_url

test_urls = [
    "https://example.com",
    "http://localhost:5000",
    "http://127.0.0.1",
    "ftp://example.com"
]

for url in test_urls:
    result = is_safe_url(url)
    print(url, ":", result)

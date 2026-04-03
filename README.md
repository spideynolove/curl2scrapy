# curl2scrapy

Convert a cURL command (from browser DevTools) into ready-to-run Scrapy request code.

## Install

```bash
pip install -e .
# Optional strategies:
pip install -e ".[impersonate]"   # scrapy-impersonate (TLS fingerprint)
pip install -e ".[playwright]"    # scrapy-playwright (browser automation)
```

## Quick Start

```bash
# Paste a cURL command, get Scrapy code
curl2scrapy "curl 'https://httpbin.org/post' -X POST -H 'Content-Type: application/json' --data '{\"key\": \"value\"}'"
```

Output:

```python
from scrapy.http import JsonRequest

url = 'https://httpbin.org/post'

headers = {
    "Content-Type": "application/json"
}

data = {"key": "value"}

request = JsonRequest(
    url=url,
    method='POST',
    dont_filter=True,
    headers=headers,
    data=data,
)

fetch(request)
```

## How It Works

1. **Parse** — `shlex` tokenizes the cURL string into structured data (URL, method, headers, cookies, body)
2. **Classify** — detects the right Scrapy request type: `Request`, `FormRequest`, `JsonRequest`, or multipart
3. **Validate** — hits the URL with an escalating strategy ladder to find what actually works
4. **Generate** — emits Python code tailored to the winning strategy

## Validation Ladder

The tool tries each strategy in order, stopping at the first success:

| Pass | Strategy | Requires | Timeout |
|------|----------|----------|---------|
| 1a | httpx (plain) | — | 5s |
| 1b | httpx + browser headers | — | 5s |
| 2 | Scrapy standard | scrapy | 10s |
| 3 | scrapy-impersonate | scrapy-impersonate | 15s |
| 4 | scrapy-playwright | scrapy-playwright | 30s |

If all strategies fail, a structured diagnostic report is emitted with likely causes and recommendations.

## CLI Reference

```
usage: curl2scrapy [OPTIONS] [CURL_COMMAND]

Convert a cURL command to Scrapy request code.
Reads from stdin if no argument provided.

Options:
  --scaffold DIR            Generate a full Scrapy project in DIR
  --strategy STRATEGY       Force a specific strategy: requests|requests_norm|
                            scrapy|impersonate|playwright
  --dry-run                 Parse + classify only, no validation
  --output FORMAT           Diagnostic output format: yaml (default) | json
  --proxy URL               Route validation requests through a proxy
  --no-cache                Skip cached results
  --no-validate             Skip validation, emit code immediately
  --timeout INT             Override default timeouts (seconds)
  --verbose                 Show per-strategy attempt details
```

## Examples

```bash
# Skip validation, just generate code
curl2scrapy --no-validate "curl 'https://example.com/api' -H 'Authorization: Bearer tok'"

# Parse only — see what was detected
curl2scrapy --dry-run "curl 'https://example.com' -F 'file=@photo.jpg'"

# Generate a full Scrapy project
curl2scrapy --scaffold ./my_spider "curl 'https://example.com/data'"

# Force a specific strategy
curl2scrapy --strategy impersonate "curl 'https://protected-site.com'"

# Read from pipe
echo "curl 'https://example.com'" | curl2scrapy
```

## Scaffold

`--scaffold DIR` generates a complete, runnable Scrapy project:

```
my_spider/
├── .env                       # PROXY=, USER_AGENT= stubs
├── scrapy.cfg
└── curl_project/
    ├── settings.py            # pre-configured for winning strategy
    ├── items.py, pipelines.py, middlewares.py
    └── spiders/
        └── curl_spider.py     # spider with generated request wired in
```

Settings are auto-configured based on the winning strategy (e.g., impersonate middleware, playwright reactor).

## Block Detection

The validator doesn't trust HTTP status codes alone. It checks for:

- Cloudflare (`cf-ray` header, "checking your browser" body)
- CAPTCHA pages (status 200 but blocked)
- Akamai, Incapsula, DDoS protection signals
- Empty or meaningless HTML responses

Identical response fingerprints across strategies trigger an early skip to avoid wasted time.

## Development

```bash
pip install -e ".[dev]"
pytest                    # 79 tests
pytest --cov=curl2scrapy  # coverage report
```

## License

MIT

# Setup Guide

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

## Installation Steps

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Playwright Browsers

The server uses Playwright for JavaScript rendering. Install the Chromium browser:

```bash
playwright install chromium
```

Or install all browsers:

```bash
playwright install
```

### 3. Configure Allowed Domains

Edit `src/config.py` and update the `EXAMPLE_DOMAINS` list with your allowed domains:

```python
EXAMPLE_DOMAINS = [
    DomainConfig(
        domain="example.com",
        rate_limit_per_minute=10,
        requires_js=False,
        user_agent="default"
    ),
    # Add your domains here
]
```

### 4. Run the Server

```bash
python main.py
```

The server will start on `http://0.0.0.0:8000`

### 5. Test the Server

In another terminal, run the example client:

```bash
python example_client.py
```

Or test manually with curl:

```bash
# Health check
curl http://localhost:8000/health

# List tools
curl http://localhost:8000/tools

# Scrape a page (replace with allowed domain)
curl -X POST http://localhost:8000/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "scrape_page",
    "arguments": {
      "url": "https://example.com"
    }
  }'
```

## Configuration Options

Edit `src/config.py` to customize:

- **Allowed Domains**: Add domains to scrape
- **Rate Limits**: Set requests per minute per domain
- **Cache TTL**: Set cache expiration time (default: 3600 seconds)
- **Default Timeout**: Set request timeout (default: 30 seconds)
- **Max Content Length**: Set maximum content size (default: 10MB)
- **Audit Log Path**: Set path for audit logs (default: audit.log)

## Troubleshooting

### Playwright Installation Issues

If Playwright installation fails:

```bash
# On Linux, you may need system dependencies
sudo apt-get install -y libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libasound2

# Then retry
playwright install chromium
```

### Port Already in Use

If port 8000 is already in use, edit `main.py` and change the port:

```python
uvicorn.run(
    server.app,
    host="0.0.0.0",
    port=8001,  # Change this
    log_level="info"
)
```

### Domain Not Allowed Error

Make sure the domain is added to `EXAMPLE_DOMAINS` in `src/config.py`. The domain must match exactly (subdomains are allowed if the parent domain is configured).


# Web Scraping MCP Server

A production-ready Web Scraping MCP (Model Context Protocol) Server in Python that provides controlled, safe scraping tools for AI models.

## Features

- **MCP Compatible**: Implements Model Context Protocol for seamless AI model integration
- **Three Core Tools**: `scrape_page`, `extract_links`, `extract_text`
- **Smart Scraping**: Static HTTP first, Playwright fallback for JavaScript-heavy sites
- **Security First**: Hard-coded allow list, URL validation, audit logging
- **Rate Limiting**: Per-domain rate limiting to prevent abuse
- **Caching**: Intelligent caching to reduce redundant requests
- **Structured Errors**: Machine-readable error codes for reliable error handling

## Architecture

The codebase follows a clean, modular architecture:

```
src/
├── __init__.py           # Package initialization
├── config.py             # Configuration management
├── errors.py             # Error handling and error codes
├── validators.py         # URL and domain validation
├── rate_limiter.py       # Per-domain rate limiting
├── cache.py              # Caching implementation
├── audit_logger.py       # Audit logging
├── parsers.py            # Content parsers for intent-based extraction
├── scraper.py            # Scraping engine (static + Playwright)
├── tools.py              # Tool implementations
└── mcp_server.py         # MCP server interface
```

## Installation

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Install Playwright browsers**:
```bash
playwright install chromium
```

3. **Configure allowed domains**:
Edit `src/config.py` to add your allowed domains to the `EXAMPLE_DOMAINS` list.

## Usage

### Starting the Server

```bash
python main.py
```

The server will start on `http://0.0.0.0:8000`

## Docs

- `docs/CLAUDE_DESKTOP_SETUP.md`
- `docs/CURSOR_DESKTOP_SETUP.md`
- `docs/USAGE_GUIDE.md`
- `docs/SETUP.md`
- `docs/TROUBLESHOOTING.md`
- `docs/ARCHITECTURE.md`

### API Endpoints

#### Health Check
```bash
GET /health
```

#### List Tools (MCP Tool Discovery)
```bash
GET /tools
```

Returns JSON schema definitions for all available tools.

#### Call Tool
```bash
POST /tools/call
Content-Type: application/json

{
  "name": "scrape_page",
  "arguments": {
    "url": "https://example.com",
    "timeout": 30,
    "user_agent_type": "default"
  }
}
```

#### MCP Protocol Endpoint
```bash
POST /mcp
Content-Type: application/json

{
  "method": "tools/call",
  "params": {
    "name": "scrape_page",
    "arguments": {
      "url": "https://example.com"
    }
  }
}
```

## Available Tools

### 1. `scrape_page`

Scrapes a web page and returns a cleaned DOM snapshot.

**Input:**
- `url` (required): URL to scrape
- `timeout` (optional): Timeout in seconds (default: 30)
- `user_agent_type` (optional): "default", "mobile", or "bot" (default: "default")

**Output:**
- Cleaned HTML (scripts, styles removed)
- Page metadata (title, description)
- Text content
- Content length

### 2. `extract_links`

Extracts all links from a page, deduplicated and normalized.

**Input:**
- `url` (required): URL to extract links from
- `domain_filter` (optional): Domain to filter links (default: same domain)

**Output:**
- List of canonical URLs
- Link text
- Domain information
- Total count

### 3. `extract_text`

Extracts structured text content based on extraction intent.

**Input:**
- `url` (required): URL to extract from
- `extraction_intent` (required): One of:
  - `pricing`: Extract pricing information
  - `product_features`: Extract product features and specifications
  - `headings`: Extract all headings (h1-h6)
  - `text`: Extract clean text content

**Output:**
- Structured JSON matching the intent schema

## Configuration

Edit `src/config.py` to configure:

- **Allowed Domains**: Add domains to the `EXAMPLE_DOMAINS` list
- **Rate Limits**: Set per-domain rate limits
- **Cache TTL**: Configure cache expiration time
- **Timeouts**: Set default request timeouts
- **Audit Logging**: Configure audit log path

Example domain configuration:

```python
DomainConfig(
    domain="example.com",
    rate_limit_per_minute=10,
    requires_js=False,
    user_agent="default"
)
```

## Security

- **Allow List**: Only URLs from configured domains are allowed
- **URL Validation**: Strict URL format validation
- **No Credentials**: No credentials are exposed to AI models
- **Audit Logging**: All requests are logged to `audit.log`
- **Rate Limiting**: Prevents abuse with per-domain rate limits

## Error Handling

The server returns structured errors with machine-readable codes:

- `DOMAIN_NOT_ALLOWED`: URL domain not in allow list
- `INVALID_URL`: Malformed URL
- `CONTENT_BLOCKED`: Content blocked or inaccessible
- `TIMEOUT`: Request timeout
- `NETWORK_ERROR`: Network connectivity issue
- `RATE_LIMIT_EXCEEDED`: Rate limit exceeded
- `CONTENT_TOO_LARGE`: Content exceeds size limit
- `EXTRACTION_FAILED`: Content extraction failed
- `INVALID_INTENT`: Invalid extraction intent

## Example Usage

### Python Client Example

```python
import requests

# List available tools
response = requests.get("http://localhost:8000/tools")
tools = response.json()

# Scrape a page
response = requests.post(
    "http://localhost:8000/tools/call",
    json={
        "name": "scrape_page",
        "arguments": {
            "url": "https://example.com"
        }
    }
)
result = response.json()
```

## Development

The codebase is designed to be:
- **Modular**: Clear separation of concerns
- **Extensible**: Easy to add new tools or parsers
- **Testable**: Each module can be tested independently
- **Production-Ready**: Includes error handling, logging, and security

## License

This project is provided as-is for production use.

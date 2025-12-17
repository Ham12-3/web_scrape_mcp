# Architecture Overview

## System Architecture

The Web Scraping MCP Server follows a clean, modular architecture with clear separation of concerns.

```
┌─────────────────────────────────────────────────────────────┐
│                     MCP Server Layer                        │
│  (mcp_server.py) - FastAPI, Tool Discovery, API Routes     │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                    Tools Layer                              │
│  (tools.py) - Tool Handlers (scrape_page, extract_links,   │
│              extract_text)                                  │
└──────┬──────────────┬──────────────┬────────────────────────┘
       │              │              │
┌──────▼──────┐ ┌─────▼──────┐ ┌────▼──────────────┐
│  Scraper    │ │  Parsers   │ │  Validators       │
│  Engine     │ │            │ │                   │
└──────┬──────┘ └────────────┘ └─────┬────────────┘
       │                               │
┌──────▼───────────────────────────────▼──────────────┐
│           Supporting Services                       │
│  - Rate Limiter (rate_limiter.py)                  │
│  - Cache (cache.py)                                 │
│  - Audit Logger (audit_logger.py)                  │
│  - Configuration (config.py)                       │
│  - Error Handling (errors.py)                      │
└─────────────────────────────────────────────────────┘
```

## Module Responsibilities

### Core Modules

1. **`mcp_server.py`** - MCP Protocol Implementation
   - FastAPI server setup
   - Tool discovery endpoint (`/tools`)
   - Tool execution endpoint (`/tools/call`)
   - MCP protocol endpoint (`/mcp`)
   - Error handling and JSON responses

2. **`tools.py`** - Tool Implementations
   - `ScrapePageTool`: Scrapes pages and returns cleaned DOM
   - `ExtractLinksTool`: Extracts and normalizes links
   - `ExtractTextTool`: Extracts structured content by intent
   - All tools handle validation, rate limiting, caching, and audit logging

3. **`scraper.py`** - Scraping Engine
   - Static HTTP requests (httpx + BeautifulSoup)
   - Playwright fallback for JavaScript-heavy sites
   - User agent management
   - Content size validation
   - Timeout handling

4. **`parsers.py`** - Content Parsers
   - Intent-based extraction (pricing, product_features, headings, text)
   - Rule-based parsing before AI-based parsing
   - Clean text extraction
   - Structured data extraction

5. **`validators.py`** - URL and Domain Validation
   - URL format validation
   - Allow list checking
   - URL normalization
   - Tracking parameter removal
   - Domain matching

### Supporting Modules

6. **`rate_limiter.py`** - Rate Limiting
   - Per-domain rate limiting
   - Sliding window implementation
   - Request tracking

7. **`cache.py`** - Caching
   - TTL-based caching
   - URL-based cache keys
   - Automatic expiration

8. **`audit_logger.py`** - Audit Logging
   - JSON-formatted logs
   - Request tracking
   - Error logging
   - Metadata capture

9. **`config.py`** - Configuration
   - Domain allow list
   - Rate limit settings
   - Cache configuration
   - Server settings

10. **`errors.py`** - Error Handling
    - Structured error responses
    - Machine-readable error codes
    - Error code constants

## Data Flow

### Scrape Page Flow

```
1. Request → MCP Server
2. Validate URL → Validators
3. Check Rate Limit → Rate Limiter
4. Check Cache → Cache
5. Scrape Page → Scraper Engine
   a. Try Static HTTP
   b. Fallback to Playwright if needed
6. Clean DOM → Remove scripts/styles
7. Extract Metadata → Title, description, etc.
8. Cache Result → Cache
9. Log Request → Audit Logger
10. Return Response → MCP Server → Client
```

### Extract Links Flow

```
1. Request → MCP Server
2. Validate URL → Validators
3. Check Rate Limit → Rate Limiter
4. Check Cache → Cache
5. Scrape Page → Scraper Engine
6. Extract Links → BeautifulSoup
7. Normalize URLs → Validators
8. Filter by Domain → Validators
9. Deduplicate → Tool Handler
10. Cache Result → Cache
11. Log Request → Audit Logger
12. Return Response → MCP Server → Client
```

### Extract Text Flow

```
1. Request → MCP Server
2. Validate URL → Validators
3. Check Rate Limit → Rate Limiter
4. Check Cache → Cache
5. Scrape Page → Scraper Engine
6. Parse by Intent → Parsers
   a. Rule-based extraction
   b. Intent-specific parsing
7. Validate Structure → Parsers
8. Cache Result → Cache
9. Log Request → Audit Logger
10. Return Response → MCP Server → Client
```

## Security Architecture

### Multi-Layer Security

1. **URL Validation Layer**
   - Format validation
   - Scheme validation (HTTP/HTTPS only)
   - Domain allow list check

2. **Rate Limiting Layer**
   - Per-domain rate limits
   - Sliding window tracking
   - Automatic rejection of excess requests

3. **Content Validation Layer**
   - Size limits
   - Content type checking
   - Malformed content handling

4. **Audit Logging Layer**
   - All requests logged
   - Error tracking
   - Metadata capture

## Extension Points

The architecture is designed for easy extension:

1. **New Tools**: Add tool class in `tools.py`, register in `mcp_server.py`
2. **New Parsers**: Add parser method in `parsers.py`, add to intent map
3. **New Validators**: Add validation function in `validators.py`
4. **Custom Scrapers**: Extend `ScrapingEngine` class in `scraper.py`
5. **Custom Config**: Extend `ServerConfig` in `config.py`

## Error Handling Strategy

- **Structured Errors**: All errors return machine-readable codes
- **No Stack Traces**: Stack traces never exposed to clients
- **Graceful Degradation**: Fallback mechanisms (static → dynamic)
- **Clear Messages**: Human-readable error messages
- **Error Codes**: Standardized error codes for programmatic handling

## Performance Optimizations

1. **Caching**: TTL-based caching reduces redundant requests
2. **Static First**: Fast static requests before expensive Playwright
3. **Connection Pooling**: httpx connection reuse
4. **Lazy Loading**: Playwright only initialized when needed
5. **Content Limits**: Prevents memory issues with large pages


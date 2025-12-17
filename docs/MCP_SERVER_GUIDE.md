# How the MCP Server Works

This guide explains how the Web Scraping MCP Server implements the Model Context Protocol (MCP) and how AI models interact with it.

## What is MCP?

The **Model Context Protocol (MCP)** is a standardized protocol that allows AI models to:
- Discover available tools
- Call tools with structured inputs
- Receive structured outputs
- Handle errors gracefully

Our MCP server exposes web scraping capabilities as tools that AI models can use without needing direct access to scraping logic, credentials, or infrastructure.

## Server Architecture

```
AI Model/Client
    │
    │ HTTP Requests
    │
    ▼
┌─────────────────────────────────┐
│   MCP Server (FastAPI)          │
│   - Tool Discovery              │
│   - Tool Execution              │
│   - Error Handling              │
└──────────────┬──────────────────┘
               │
               ▼
        ┌──────────────┐
        │ Tool Handlers│
        │ - scrape_page│
        │ - extract_links│
        │ - extract_text│
        └──────────────┘
```

## How It Works

### 1. Tool Discovery

When an AI model needs to know what tools are available, it calls the tool discovery endpoint.

**Endpoint:** `GET /tools`

**Response:**
```json
[
  {
    "name": "scrape_page",
    "description": "Scrape a web page and return cleaned DOM snapshot with metadata",
    "inputSchema": {
      "type": "object",
      "properties": {
        "url": {
          "type": "string",
          "description": "URL to scrape"
        },
        "timeout": {
          "type": "integer",
          "description": "Optional timeout in seconds",
          "default": 30
        },
        "user_agent_type": {
          "type": "string",
          "enum": ["default", "mobile", "bot"],
          "description": "Optional user agent type",
          "default": "default"
        }
      },
      "required": ["url"]
    }
  },
  {
    "name": "extract_links",
    "description": "Extract all links from a page, deduplicated and normalized",
    "inputSchema": {
      "type": "object",
      "properties": {
        "url": {
          "type": "string",
          "description": "URL to extract links from"
        },
        "domain_filter": {
          "type": "string",
          "description": "Optional domain to filter links"
        }
      },
      "required": ["url"]
    }
  },
  {
    "name": "extract_text",
    "description": "Extract structured text content based on extraction intent",
    "inputSchema": {
      "type": "object",
      "properties": {
        "url": {
          "type": "string",
          "description": "URL to extract from"
        },
        "extraction_intent": {
          "type": "string",
          "enum": ["pricing", "product_features", "headings", "text"],
          "description": "Intent for extraction"
        }
      },
      "required": ["url", "extraction_intent"]
    }
  }
]
```

**How AI Models Use This:**
1. AI model calls `GET /tools` to discover available tools
2. Server returns JSON schema for each tool
3. AI model uses the schema to understand:
   - What tools are available
   - What parameters each tool accepts
   - What parameters are required vs optional
   - What values are valid (enums, types, etc.)

### 2. Tool Execution

Once an AI model knows what tools are available, it can call them with structured inputs.

**Endpoint:** `POST /tools/call`

**Request Format:**
```json
{
  "name": "scrape_page",
  "arguments": {
    "url": "https://example.com",
    "timeout": 30,
    "user_agent_type": "default"
  }
}
```

**Response Format (Success):**
```json
{
  "content": [
    {
      "type": "text",
      "text": "{...result data...}"
    }
  ],
  "isError": false,
  "result": {
    "url": "https://example.com",
    "title": "Example Domain",
    "description": "This is an example domain",
    "content_length": 12345,
    "cleaned_html": "<html>...</html>",
    "text_content": "Clean text content...",
    "metadata": {
      "domain": "example.com",
      "requires_js": false,
      "user_agent_type": "default"
    }
  }
}
```

**Response Format (Error):**
```json
{
  "content": [
    {
      "type": "text",
      "text": "Error: DOMAIN_NOT_ALLOWED - Domain 'example.com' is not in the allow list"
    }
  ],
  "isError": true,
  "error": {
    "error_code": "DOMAIN_NOT_ALLOWED",
    "message": "Domain 'example.com' is not in the allow list",
    "details": {
      "domain": "example.com",
      "url": "https://example.com"
    }
  }
}
```

### 3. MCP Protocol Endpoint

For full MCP protocol compliance, the server also supports the standard MCP endpoint.

**Endpoint:** `POST /mcp`

**Request Format:**
```json
{
  "method": "tools/list",
  "params": {}
}
```

or

```json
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

**Response Format:**
- For `tools/list`: Returns list of tool definitions
- For `tools/call`: Returns tool execution result

## Request Flow

Here's what happens when an AI model calls a tool:

```
1. AI Model sends POST /tools/call
   └─> Request: {"name": "scrape_page", "arguments": {...}}

2. MCP Server receives request
   └─> Validates tool name exists
   └─> Extracts tool name and arguments

3. Tool Handler executes
   └─> Validates URL against allow list
   └─> Checks rate limits
   └─> Checks cache
   └─> If not cached:
       ├─> Scrapes page (static HTTP or Playwright)
       ├─> Processes content
       └─> Caches result
   └─> Logs request to audit log

4. Response returned
   └─> Success: Returns structured data
   └─> Error: Returns error code and message

5. AI Model receives response
   └─> Parses result or handles error
   └─> Uses data for its task
```

## Security Flow

Every request goes through multiple security layers:

```
Request
  │
  ├─> URL Validation
  │   └─> Check URL format
  │   └─> Check domain in allow list
  │   └─> Reject if invalid
  │
  ├─> Rate Limiting
  │   └─> Check requests per minute for domain
  │   └─> Reject if limit exceeded
  │
  ├─> Content Validation
  │   └─> Check content size
  │   └─> Check content type
  │   └─> Reject if invalid
  │
  └─> Audit Logging
      └─> Log all requests
      └─> Log errors
      └─> Track metadata
```

## Example Interactions

### Example 1: AI Model Scrapes a Page

**AI Model Request:**
```http
POST /tools/call HTTP/1.1
Content-Type: application/json

{
  "name": "scrape_page",
  "arguments": {
    "url": "https://example.com"
  }
}
```

**Server Processing:**
1. Validates `example.com` is in allow list ✓
2. Checks rate limit for `example.com` ✓
3. Checks cache (miss)
4. Scrapes page using static HTTP
5. Cleans DOM (removes scripts, styles)
6. Extracts metadata
7. Caches result
8. Logs to audit.log

**Server Response:**
```json
{
  "content": [{"type": "text", "text": "..."}],
  "isError": false,
  "result": {
    "url": "https://example.com",
    "title": "Example Domain",
    "cleaned_html": "<html>...</html>",
    "text_content": "This domain is for use in illustrative examples..."
  }
}
```

### Example 2: AI Model Extracts Links

**AI Model Request:**
```http
POST /tools/call HTTP/1.1
Content-Type: application/json

{
  "name": "extract_links",
  "arguments": {
    "url": "https://example.com",
    "domain_filter": "example.com"
  }
}
```

**Server Response:**
```json
{
  "content": [{"type": "text", "text": "..."}],
  "isError": false,
  "result": {
    "url": "https://example.com",
    "links": [
      {
        "url": "https://example.com/page1",
        "text": "Page 1",
        "domain": "example.com"
      },
      {
        "url": "https://example.com/page2",
        "text": "Page 2",
        "domain": "example.com"
      }
    ],
    "count": 2
  }
}
```

### Example 3: AI Model Extracts Pricing

**AI Model Request:**
```http
POST /tools/call HTTP/1.1
Content-Type: application/json

{
  "name": "extract_text",
  "arguments": {
    "url": "https://example.com/product",
    "extraction_intent": "pricing"
  }
}
```

**Server Response:**
```json
{
  "content": [{"type": "text", "text": "..."}],
  "isError": false,
  "result": {
    "url": "https://example.com/product",
    "intent": "pricing",
    "data": {
      "prices": [
        {
          "amount": 99.99,
          "currency": "USD",
          "text": "$99.99"
        }
      ],
      "currency": "USD"
    }
  }
}
```

### Example 4: Error Handling

**AI Model Request (Invalid Domain):**
```http
POST /tools/call HTTP/1.1
Content-Type: application/json

{
  "name": "scrape_page",
  "arguments": {
    "url": "https://not-allowed.com"
  }
}
```

**Server Response:**
```json
{
  "content": [
    {
      "type": "text",
      "text": "Error: DOMAIN_NOT_ALLOWED - Domain 'not-allowed.com' is not in the allow list"
    }
  ],
  "isError": true,
  "error": {
    "error_code": "DOMAIN_NOT_ALLOWED",
    "message": "Domain 'not-allowed.com' is not in the allow list",
    "details": {
      "domain": "not-allowed.com",
      "url": "https://not-allowed.com"
    }
  }
}
```

## Integration with AI Models

### How AI Models Discover Tools

1. **Initial Discovery:**
   ```python
   # AI model code (pseudo-code)
   response = requests.get("http://localhost:8000/tools")
   tools = response.json()
   
   # AI model now knows:
   # - scrape_page(url, timeout?, user_agent_type?)
   # - extract_links(url, domain_filter?)
   # - extract_text(url, extraction_intent)
   ```

2. **Tool Selection:**
   - AI model analyzes user request
   - Matches request to available tools
   - Selects appropriate tool(s)

3. **Tool Execution:**
   ```python
   # AI model code (pseudo-code)
   result = requests.post(
       "http://localhost:8000/tools/call",
       json={
           "name": "scrape_page",
           "arguments": {"url": user_requested_url}
       }
   )
   
   if result.json()["isError"]:
       # Handle error
       error = result.json()["error"]
       # AI model can reason about error_code
   else:
       # Use result
       data = result.json()["result"]
       # AI model processes data
   ```

### Benefits for AI Models

1. **No Scraping Logic Needed:**
   - AI model doesn't need to know about BeautifulSoup, Playwright, etc.
   - All scraping complexity is abstracted away

2. **Structured Data:**
   - Consistent JSON responses
   - Clear error codes
   - Predictable formats

3. **Security:**
   - AI model can't access credentials
   - Can't scrape arbitrary sites
   - All requests are logged and rate-limited

4. **Reliability:**
   - Caching reduces redundant requests
   - Rate limiting prevents abuse
   - Error handling is consistent

## Error Codes

The server returns machine-readable error codes that AI models can handle programmatically:

| Error Code | Meaning | When It Occurs |
|------------|---------|----------------|
| `DOMAIN_NOT_ALLOWED` | Domain not in allow list | URL domain not configured |
| `INVALID_URL` | Malformed URL | URL format is invalid |
| `CONTENT_BLOCKED` | Content inaccessible | HTTP error, wrong content type |
| `TIMEOUT` | Request timeout | Page takes too long to load |
| `NETWORK_ERROR` | Network issue | Connection failed |
| `RATE_LIMIT_EXCEEDED` | Too many requests | Rate limit exceeded for domain |
| `CONTENT_TOO_LARGE` | Content too big | Page exceeds size limit |
| `EXTRACTION_FAILED` | Extraction failed | Parser couldn't extract content |
| `INVALID_INTENT` | Invalid extraction intent | Intent not in allowed list |
| `PARSING_ERROR` | HTML parsing failed | BeautifulSoup couldn't parse HTML |

## Caching Strategy

The server caches results to improve performance:

1. **Cache Key Format:**
   - `scrape_page:{url}:{timeout}:{user_agent_type}`
   - `extract_links:{url}:{domain_filter}`
   - `extract_text:{url}:{extraction_intent}`

2. **Cache Behavior:**
   - TTL-based expiration (default: 3600 seconds)
   - Automatic cleanup of expired entries
   - Reduces redundant scraping

3. **Cache Benefits:**
   - Faster responses for repeated requests
   - Reduced load on target websites
   - Lower bandwidth usage

## Rate Limiting

Per-domain rate limiting prevents abuse:

1. **How It Works:**
   - Tracks requests per domain
   - Sliding 1-minute window
   - Rejects requests when limit exceeded

2. **Configuration:**
   - Set per domain in `src/config.py`
   - Example: `rate_limit_per_minute=10`

3. **Error Response:**
   - Returns `RATE_LIMIT_EXCEEDED` error code
   - Includes remaining requests in details

## Audit Logging

All requests are logged for compliance and monitoring:

**Log Format (JSON Lines):**
```json
{"timestamp": "2024-01-15T10:30:00", "tool": "scrape_page", "url": "https://example.com", "status": "success", "metadata": {"cached": false}}
{"timestamp": "2024-01-15T10:30:05", "tool": "extract_links", "url": "https://example.com", "status": "error", "error_code": "RATE_LIMIT_EXCEEDED"}
```

**Log Location:** `audit.log` (configurable in `src/config.py`)

## Summary

The MCP server works as a **controlled interface** between AI models and web scraping capabilities:

1. **Discovery:** AI models discover available tools via `/tools`
2. **Execution:** AI models call tools via `/tools/call` with structured inputs
3. **Security:** All requests are validated, rate-limited, and logged
4. **Response:** Structured JSON responses with data or error codes
5. **Caching:** Results are cached to improve performance
6. **Abstraction:** AI models don't need scraping knowledge or credentials

This design allows AI models to safely and reliably extract web data without direct access to scraping infrastructure.


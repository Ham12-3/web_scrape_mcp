# Testing Guide for MCP Server

This guide shows you how to test the Web Scraping MCP Server step by step.

## Prerequisites

Before testing, make sure you have:

1. **Installed dependencies:**
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

2. **Configured allowed domains:**
   Edit `src/config.py` and add test domains to `EXAMPLE_DOMAINS`:
   ```python
   EXAMPLE_DOMAINS = [
       DomainConfig(
           domain="example.com",
           rate_limit_per_minute=10,
           requires_js=False,
           user_agent="default"
       ),
       # Add your test domains here
   ]
   ```

## Step 1: Start the Server

Open a terminal and start the server:

```bash
python main.py
```

You should see output like:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

**Keep this terminal open** - the server needs to keep running.

## Step 2: Test the Health Endpoint

Open a **new terminal** and test if the server is running:

### Using curl:
```bash
curl http://localhost:8000/health
```

**Expected response:**
```json
{"status":"healthy","version":"1.0.0"}
```

### Using Python:
```python
import requests
response = requests.get("http://localhost:8000/health")
print(response.json())
# Output: {'status': 'healthy', 'version': '1.0.0'}
```

### Using Browser:
Open: `http://localhost:8000/health`

## Step 3: Test Tool Discovery

Test that the server can list available tools:

### Using curl:
```bash
curl http://localhost:8000/tools
```

### Using Python:
```python
import requests
import json

response = requests.get("http://localhost:8000/tools")
tools = response.json()
print(json.dumps(tools, indent=2))
```

**Expected response:** A JSON array with 3 tool definitions (scrape_page, extract_links, extract_text)

### Using Browser:
Open: `http://localhost:8000/tools`

## Step 4: Test Each Tool

### Test 1: `scrape_page` Tool

#### Using curl:
```bash
curl -X POST http://localhost:8000/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "scrape_page",
    "arguments": {
      "url": "https://example.com"
    }
  }'
```

#### Using Python:
```python
import requests
import json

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
print(json.dumps(result, indent=2))
```

**What to check:**
- ✅ Response has `"isError": false`
- ✅ Response has `"result"` with `url`, `title`, `cleaned_html`, `text_content`
- ✅ No error codes

**Expected response structure:**
```json
{
  "content": [...],
  "isError": false,
  "result": {
    "url": "https://example.com",
    "title": "Example Domain",
    "description": "...",
    "content_length": 1234,
    "cleaned_html": "<html>...</html>",
    "text_content": "This domain is for use...",
    "metadata": {...}
  }
}
```

### Test 2: `extract_links` Tool

#### Using curl:
```bash
curl -X POST http://localhost:8000/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "extract_links",
    "arguments": {
      "url": "https://example.com"
    }
  }'
```

#### Using Python:
```python
response = requests.post(
    "http://localhost:8000/tools/call",
    json={
        "name": "extract_links",
        "arguments": {
            "url": "https://example.com"
        }
    }
)
print(json.dumps(response.json(), indent=2))
```

**What to check:**
- ✅ Response has `"isError": false`
- ✅ Response has `"result"` with `links` array
- ✅ Links are normalized (no tracking parameters)
- ✅ Links are deduplicated

### Test 3: `extract_text` Tool

#### Test with "headings" intent:
```bash
curl -X POST http://localhost:8000/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "extract_text",
    "arguments": {
      "url": "https://example.com",
      "extraction_intent": "headings"
    }
  }'
```

#### Test with "pricing" intent:
```bash
curl -X POST http://localhost:8000/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "extract_text",
    "arguments": {
      "url": "https://example.com",
      "extraction_intent": "pricing"
    }
  }'
```

#### Test with "text" intent:
```bash
curl -X POST http://localhost:8000/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "extract_text",
    "arguments": {
      "url": "https://example.com",
      "extraction_intent": "text"
    }
  }'
```

**What to check:**
- ✅ Each intent returns appropriate structured data
- ✅ "headings" returns array of headings with levels
- ✅ "pricing" returns prices array
- ✅ "text" returns clean text content

## Step 5: Test Error Handling

### Test 1: Invalid Domain (Not in Allow List)

```bash
curl -X POST http://localhost:8000/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "scrape_page",
    "arguments": {
      "url": "https://not-allowed.com"
    }
  }'
```

**Expected response:**
```json
{
  "content": [...],
  "isError": true,
  "error": {
    "error_code": "DOMAIN_NOT_ALLOWED",
    "message": "Domain 'not-allowed.com' is not in the allow list",
    "details": {...}
  }
}
```

### Test 2: Invalid URL Format

```bash
curl -X POST http://localhost:8000/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "scrape_page",
    "arguments": {
      "url": "not-a-valid-url"
    }
  }'
```

**Expected:** `INVALID_URL` error code

### Test 3: Invalid Tool Name

```bash
curl -X POST http://localhost:8000/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "invalid_tool",
    "arguments": {}
  }'
```

**Expected:** Error about unknown tool

### Test 4: Missing Required Parameter

```bash
curl -X POST http://localhost:8000/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "scrape_page",
    "arguments": {}
  }'
```

**Expected:** Validation error

### Test 5: Invalid Extraction Intent

```bash
curl -X POST http://localhost:8000/tools/call \
  -H "Content-Type: application/json" \
  -d '{
    "name": "extract_text",
    "arguments": {
      "url": "https://example.com",
      "extraction_intent": "invalid_intent"
    }
  }'
```

**Expected:** `INVALID_INTENT` error code

## Step 6: Test Using the Example Client

The project includes `example_client.py` for easy testing:

```bash
python example_client.py
```

This will:
1. List all available tools
2. Show example usage (commented out)

To actually test, edit `example_client.py` and uncomment the examples:

```python
if __name__ == "__main__":
    tools = list_tools()
    
    # Uncomment these to test:
    scrape_page("https://example.com")
    extract_links("https://example.com")
    extract_text("https://example.com", "headings")
```

## Step 7: Test Caching

Test that caching works by making the same request twice:

```python
import requests
import time

url = "https://example.com"

# First request (should scrape)
start = time.time()
response1 = requests.post(
    "http://localhost:8000/tools/call",
    json={"name": "scrape_page", "arguments": {"url": url}}
)
time1 = time.time() - start
print(f"First request took: {time1:.2f} seconds")

# Second request (should use cache)
start = time.time()
response2 = requests.post(
    "http://localhost:8000/tools/call",
    json={"name": "scrape_page", "arguments": {"url": url}}
)
time2 = time.time() - start
print(f"Second request took: {time2:.2f} seconds")

# Second request should be faster
assert time2 < time1, "Cache should make second request faster"
```

**Expected:** Second request is significantly faster (cached).

## Step 8: Test Rate Limiting

To test rate limiting, you need to configure a low rate limit first:

1. Edit `src/config.py`:
   ```python
   DomainConfig(
       domain="example.com",
       rate_limit_per_minute=2,  # Very low limit
       ...
   )
   ```

2. Restart the server

3. Make multiple rapid requests:
   ```python
   import requests
   
   for i in range(5):
       response = requests.post(
           "http://localhost:8000/tools/call",
           json={
               "name": "scrape_page",
               "arguments": {"url": "https://example.com"}
           }
       )
       print(f"Request {i+1}: {response.json().get('error', {}).get('error_code', 'SUCCESS')}")
   ```

**Expected:** First 2 requests succeed, subsequent requests return `RATE_LIMIT_EXCEEDED` error.

## Step 9: Test MCP Protocol Endpoint

Test the standard MCP protocol endpoint:

### List tools via MCP:
```bash
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "method": "tools/list",
    "params": {}
  }'
```

### Call tool via MCP:
```bash
curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "method": "tools/call",
    "params": {
      "name": "scrape_page",
      "arguments": {
        "url": "https://example.com"
      }
    }
  }'
```

## Step 10: Verify Audit Logging

Check that requests are being logged:

```bash
# View the audit log
cat audit.log

# Or on Windows:
type audit.log

# Or tail the log (Linux/Mac):
tail -f audit.log
```

**Expected:** JSON lines with request details:
```json
{"timestamp": "2024-01-15T10:30:00", "tool": "scrape_page", "url": "https://example.com", "status": "success", "metadata": {"cached": false}}
```

## Step 11: Test with Postman or HTTP Client

### Postman Collection

Create a Postman collection with these requests:

1. **Health Check**
   - Method: GET
   - URL: `http://localhost:8000/health`

2. **List Tools**
   - Method: GET
   - URL: `http://localhost:8000/tools`

3. **Scrape Page**
   - Method: POST
   - URL: `http://localhost:8000/tools/call`
   - Body (JSON):
     ```json
     {
       "name": "scrape_page",
       "arguments": {
         "url": "https://example.com"
       }
     }
     ```

4. **Extract Links**
   - Method: POST
   - URL: `http://localhost:8000/tools/call`
   - Body (JSON):
     ```json
     {
       "name": "extract_links",
       "arguments": {
         "url": "https://example.com"
       }
     }
     ```

5. **Extract Text**
   - Method: POST
   - URL: `http://localhost:8000/tools/call`
   - Body (JSON):
     ```json
     {
       "name": "extract_text",
       "arguments": {
         "url": "https://example.com",
         "extraction_intent": "headings"
       }
     }
     ```

## Step 12: Automated Testing Script

Create a comprehensive test script:

```python
#!/usr/bin/env python3
"""Comprehensive test script for MCP Server."""

import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint."""
    print("Testing health endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    print("✅ Health check passed")

def test_list_tools():
    """Test tool discovery."""
    print("\nTesting tool discovery...")
    response = requests.get(f"{BASE_URL}/tools")
    assert response.status_code == 200
    tools = response.json()
    assert len(tools) == 3
    tool_names = [tool["name"] for tool in tools]
    assert "scrape_page" in tool_names
    assert "extract_links" in tool_names
    assert "extract_text" in tool_names
    print("✅ Tool discovery passed")

def test_scrape_page():
    """Test scrape_page tool."""
    print("\nTesting scrape_page tool...")
    response = requests.post(
        f"{BASE_URL}/tools/call",
        json={
            "name": "scrape_page",
            "arguments": {"url": "https://example.com"}
        }
    )
    result = response.json()
    assert not result.get("isError", True), f"Error: {result.get('error')}"
    assert "result" in result
    assert result["result"]["url"] == "https://example.com"
    print("✅ scrape_page test passed")

def test_extract_links():
    """Test extract_links tool."""
    print("\nTesting extract_links tool...")
    response = requests.post(
        f"{BASE_URL}/tools/call",
        json={
            "name": "extract_links",
            "arguments": {"url": "https://example.com"}
        }
    )
    result = response.json()
    assert not result.get("isError", True)
    assert "result" in result
    assert "links" in result["result"]
    print("✅ extract_links test passed")

def test_extract_text():
    """Test extract_text tool."""
    print("\nTesting extract_text tool...")
    for intent in ["headings", "text", "pricing", "product_features"]:
        response = requests.post(
            f"{BASE_URL}/tools/call",
            json={
                "name": "extract_text",
                "arguments": {
                    "url": "https://example.com",
                    "extraction_intent": intent
                }
            }
        )
        result = response.json()
        assert not result.get("isError", True), f"Error with intent {intent}: {result.get('error')}"
        assert "result" in result
        print(f"  ✅ Intent '{intent}' passed")

def test_error_handling():
    """Test error handling."""
    print("\nTesting error handling...")
    
    # Test invalid domain
    response = requests.post(
        f"{BASE_URL}/tools/call",
        json={
            "name": "scrape_page",
            "arguments": {"url": "https://not-allowed.com"}
        }
    )
    result = response.json()
    assert result.get("isError", False), "Should return error for invalid domain"
    assert result["error"]["error_code"] == "DOMAIN_NOT_ALLOWED"
    print("  ✅ Invalid domain error handled")
    
    # Test invalid tool
    response = requests.post(
        f"{BASE_URL}/tools/call",
        json={
            "name": "invalid_tool",
            "arguments": {}
        }
    )
    assert response.status_code == 400
    print("  ✅ Invalid tool error handled")

def test_caching():
    """Test caching."""
    print("\nTesting caching...")
    url = "https://example.com"
    
    # First request
    start = time.time()
    response1 = requests.post(
        f"{BASE_URL}/tools/call",
        json={"name": "scrape_page", "arguments": {"url": url}}
    )
    time1 = time.time() - start
    
    # Second request (should be cached)
    start = time.time()
    response2 = requests.post(
        f"{BASE_URL}/tools/call",
        json={"name": "scrape_page", "arguments": {"url": url}}
    )
    time2 = time.time() - start
    
    assert time2 < time1, "Cached request should be faster"
    print(f"  ✅ Caching works (first: {time1:.2f}s, cached: {time2:.2f}s)")

if __name__ == "__main__":
    print("=" * 50)
    print("MCP Server Test Suite")
    print("=" * 50)
    
    try:
        test_health()
        test_list_tools()
        test_scrape_page()
        test_extract_links()
        test_extract_text()
        test_error_handling()
        test_caching()
        
        print("\n" + "=" * 50)
        print("✅ All tests passed!")
        print("=" * 50)
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        raise
```

Save as `test_server.py` and run:
```bash
python test_server.py
```

## Quick Test Checklist

- [ ] Server starts without errors
- [ ] Health endpoint returns `{"status": "healthy"}`
- [ ] Tool discovery returns 3 tools
- [ ] `scrape_page` returns cleaned HTML
- [ ] `extract_links` returns normalized links
- [ ] `extract_text` works with all intents
- [ ] Invalid domain returns error
- [ ] Invalid URL returns error
- [ ] Invalid tool name returns error
- [ ] Caching works (second request faster)
- [ ] Audit log is created and populated
- [ ] Rate limiting works (if configured)

## Troubleshooting

### Server won't start
- Check if port 8000 is already in use
- Verify all dependencies are installed
- Check Python version (3.8+)

### "Domain not allowed" errors
- Add domain to `EXAMPLE_DOMAINS` in `src/config.py`
- Restart server after changing config

### Playwright errors
- Run `playwright install chromium`
- Check system dependencies (see SETUP.md)

### Connection refused
- Make sure server is running
- Check you're using the correct URL (`http://localhost:8000`)

## Next Steps

Once basic testing passes:
1. Test with real websites (add to allow list)
2. Test rate limiting with multiple requests
3. Test error scenarios
4. Monitor audit logs
5. Test with actual AI model integration


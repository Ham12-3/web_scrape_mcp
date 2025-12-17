# Troubleshooting: MCP Server Not Appearing in Claude Desktop

## Problem
Claude Desktop is only showing default tools (Filesystem, Web Tools, Artifacts) but NOT your web-scraping MCP server tools.

## Quick Verification Steps

### Step 1: Verify Configuration File Location

The config file should be at:
```
C:\Users\mobol\AppData\Roaming\Claude\claude_desktop_config.json
```

**Check if file exists:**
1. Press `Win + R`
2. Type: `%APPDATA%\Claude`
3. Press Enter
4. Look for `claude_desktop_config.json`

### Step 2: Verify Configuration Format

Your config should look exactly like this (no extra commas, valid JSON):

```json
{
  "mcpServers": {
    "web-scraping": {
      "command": "python",
      "args": [
        "C:\\Users\\mobol\\Downloads\\web_scrape_mcp\\mcp_stdio_server.py"
      ],
      "env": {
        "PYTHONPATH": "C:\\Users\\mobol\\Downloads\\web_scrape_mcp"
      }
    }
  }
}
```

**Common issues:**
- ❌ Trailing comma after last item
- ❌ Missing quotes around keys
- ❌ Wrong path separators (use `\\` not `/`)
- ❌ File not saved properly

### Step 3: Test Server Manually

Run this to test if the server works:

```bash
cd C:\Users\mobol\Downloads\web_scrape_mcp
python mcp_stdio_server.py
```

**Expected:** It should wait for input (this is normal - it's reading from stdin)

**If you get errors:**
- Import errors → Dependencies not installed
- File not found → Wrong path
- Python not found → Python not in PATH

### Step 4: Check Claude Desktop Logs

1. Close Claude Desktop
2. Open: `%APPDATA%\Claude\logs\`
3. Look for recent log files
4. Search for "mcp" or "web-scraping" in the logs
5. Look for error messages

### Step 5: Verify Python Path

Test if `python` command works:

```bash
python --version
```

If it doesn't work, you might need to use full path in config:

```json
{
  "mcpServers": {
    "web-scraping": {
      "command": "C:\\Python313\\python.exe",
      "args": [
        "C:\\Users\\mobol\\Downloads\\web_scrape_mcp\\mcp_stdio_server.py"
      ],
      "env": {
        "PYTHONPATH": "C:\\Users\\mobol\\Downloads\\web_scrape_mcp"
      }
    }
  }
}
```

## Common Fixes

### Fix 1: Restart Claude Desktop Completely

1. **Close ALL Claude Desktop windows**
2. **Check Task Manager** - Make sure no Claude processes are running
3. **Wait 5 seconds**
4. **Reopen Claude Desktop**

### Fix 2: Check JSON Syntax

Use a JSON validator:
- Online: https://jsonlint.com/
- Or in Python: `python -m json.tool claude_desktop_config.json`

### Fix 3: Verify File Paths

Make sure:
- ✅ `mcp_stdio_server.py` exists at that exact path
- ✅ Path uses double backslashes `\\`
- ✅ No typos in the path

### Fix 4: Test Server Directly

Create a test script:

```python
# test_server_manual.py
import json
import subprocess
import sys

server_path = r"C:\Users\mobol\Downloads\web_scrape_mcp\mcp_stdio_server.py"

# Test initialize request
test_request = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {"name": "test", "version": "1.0"}
    }
}

process = subprocess.Popen(
    ["python", server_path],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)

request_json = json.dumps(test_request) + "\n"
stdout, stderr = process.communicate(input=request_json, timeout=5)

print("STDOUT:", stdout)
if stderr:
    print("STDERR:", stderr)

if stdout:
    try:
        response = json.loads(stdout.strip())
        print("✅ Server responds correctly!")
        print("Response:", json.dumps(response, indent=2))
    except:
        print("❌ Invalid response")
```

Run: `python test_server_manual.py`

## Alternative: Check Claude Desktop Settings

Some versions of Claude Desktop have a UI for MCP servers:

1. Open Claude Desktop
2. Go to Settings (Ctrl+,)
3. Look for "MCP Servers" or "Model Context Protocol"
4. Check if "web-scraping" appears in the list
5. Check if it shows as "Connected" or has an error

## Still Not Working?

If none of the above works, try:

1. **Check Claude Desktop version** - Make sure it's the latest version
2. **Check if MCP is enabled** - Some versions require enabling MCP support
3. **Try different command format:**
   ```json
   {
     "mcpServers": {
       "web-scraping": {
         "command": "python",
         "args": [
           "-u",
           "C:\\Users\\mobol\\Downloads\\web_scrape_mcp\\mcp_stdio_server.py"
         ],
         "env": {
           "PYTHONPATH": "C:\\Users\\mobol\\Downloads\\web_scrape_mcp",
           "PYTHONUNBUFFERED": "1"
         }
       }
     }
   }
   ```

4. **Check Claude Desktop documentation** - MCP support might have specific requirements

## Expected Result

When working correctly, Claude should say something like:

"I have access to several types of tools:

**Web Scraping Tools**
- scrape_page - Scrape a web page and return cleaned DOM snapshot
- extract_links - Extract all links from a page
- extract_text - Extract structured text content

**Filesystem Tools**
- ... (default tools)

**Web Tools**
- ... (default tools)"

If you see the web scraping tools listed, it's working! 🎉


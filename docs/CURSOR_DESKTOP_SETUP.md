# Using MCP Server with Cursor Desktop

This guide shows you how to connect your MCP server to Cursor Desktop so you can use web scraping tools directly in Cursor.

## What is Cursor Desktop MCP Support?

Cursor Desktop can connect to MCP servers to provide AI assistants with additional tools and capabilities. Your web scraping MCP server will give Cursor's AI access to scraping tools.

## Setup Steps

### Step 1: Locate Cursor Configuration

Cursor Desktop stores its configuration in a settings file. The location depends on your OS:

**Windows:**
```
%APPDATA%\Cursor\User\globalStorage\cursor.mcp\settings.json
```
Or:
```
C:\Users\mobol\AppData\Roaming\Cursor\User\globalStorage\cursor.mcp\settings.json
```

**macOS:**
```
~/Library/Application Support/Cursor/User/globalStorage/cursor.mcp/settings.json
```

**Linux:**
```
~/.config/Cursor/User/globalStorage/cursor.mcp/settings.json
```

### Step 2: Create/Edit MCP Configuration

1. **Open Cursor Desktop**
2. **Open Settings:**
   - Press `Ctrl+,` (Windows/Linux) or `Cmd+,` (Mac)
   - Or go to File → Preferences → Settings

3. **Search for "MCP"** in settings

4. **Or manually edit the config file:**

Create/edit the MCP settings file and add:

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

**Important:** 
- Replace the path with your actual project path
- Use **full absolute paths**
- On Windows, use double backslashes (`\\`)

### Step 3: Alternative - Cursor Settings UI

If Cursor has a UI for MCP servers:

1. Open Cursor Settings
2. Look for "MCP Servers" or "Model Context Protocol"
3. Click "Add Server" or "+"
4. Fill in:
   - **Name:** `web-scraping`
   - **Command:** `python`
   - **Args:** `["C:\\Users\\mobol\\Downloads\\web_scrape_mcp\\mcp_stdio_server.py"]`
   - **Environment:** `{"PYTHONPATH": "C:\\Users\\mobol\\Downloads\\web_scrape_mcp"}`

### Step 4: Verify Python Path

Make sure Python is accessible. Test in terminal:

```bash
python --version
```

If `python` doesn't work, try `python3` and update the config:

```json
{
  "mcpServers": {
    "web-scraping": {
      "command": "python3",
      "args": [...]
    }
  }
}
```

### Step 5: Restart Cursor

Close and reopen Cursor Desktop completely for changes to take effect.

## Testing the Connection

### Method 1: Check MCP Status

1. Open Cursor
2. Look for MCP server status indicator (usually in status bar)
3. Check if "web-scraping" appears as connected

### Method 2: Test in Chat

Open Cursor's AI chat and try:

1. **List available tools:**
   ```
   What tools do you have available for web scraping?
   ```

2. **Test scraping:**
   ```
   Scrape example.com and show me the title and main content
   ```

3. **Extract links:**
   ```
   Extract all links from example.com
   ```

### Method 3: Check Cursor Logs

If it's not working, check Cursor's logs:

**Windows:**
```
%APPDATA%\Cursor\logs\
```

Look for MCP-related errors.

## Troubleshooting

### Server Not Appearing

1. **Check file paths** - Use absolute paths, not relative
2. **Check Python** - Verify `python` command works
3. **Check JSON syntax** - Validate your config JSON
4. **Check file permissions** - Make sure Cursor can read the files

### Tools Not Working

1. **Check domain allow list** - Make sure domains are in `src/config.py`
2. **Check server logs** - Look for error messages
3. **Test server directly:**
   ```bash
   python mcp_stdio_server.py
   ```

### Python Path Issues

If Python isn't found:

1. **Use full Python path:**
   ```json
   {
     "command": "C:\\Python313\\python.exe",
     "args": [...]
   }
   ```

2. **Or add Python to PATH** environment variable

### Import Errors

If you get import errors:

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set PYTHONPATH in config:**
   ```json
   {
     "env": {
       "PYTHONPATH": "C:\\Users\\mobol\\Downloads\\web_scrape_mcp"
     }
   }
   ```

## Using MCP Tools in Cursor

Once connected, you can use the tools in Cursor's AI chat:

### Example Prompts:

1. **Scrape a page:**
   ```
   Use the scrape_page tool to get content from https://example.com
   ```

2. **Extract links:**
   ```
   Extract all links from https://example.com using the extract_links tool
   ```

3. **Get headings:**
   ```
   Use extract_text with headings intent on https://example.com
   ```

4. **Research workflow:**
   ```
   Scrape example.com, extract all links, then scrape the first 3 links and summarize them
   ```

## Configuration File Examples

### Windows Full Example

```json
{
  "mcpServers": {
    "web-scraping": {
      "command": "python",
      "args": [
        "C:\\Users\\mobol\\Downloads\\web_scrape_mcp\\mcp_stdio_server.py"
      ],
      "env": {
        "PYTHONPATH": "C:\\Users\\mobol\\Downloads\\web_scrape_mcp",
        "PATH": "C:\\Python313;C:\\Python313\\Scripts;%PATH%"
      }
    }
  }
}
```

### macOS/Linux Example

```json
{
  "mcpServers": {
    "web-scraping": {
      "command": "python3",
      "args": [
        "/Users/mobol/Downloads/web_scrape_mcp/mcp_stdio_server.py"
      ],
      "env": {
        "PYTHONPATH": "/Users/mobol/Downloads/web_scrape_mcp"
      }
    }
  }
}
```

## Alternative: HTTP-Based Connection

If Cursor supports HTTP-based MCP servers (check Cursor documentation), you can use:

```json
{
  "mcpServers": {
    "web-scraping": {
      "url": "http://localhost:8000",
      "type": "http"
    }
  }
}
```

Then make sure your HTTP server is running:
```bash
python main.py
```

## Quick Test Script

Create this to test if everything works:

```python
# test_cursor_mcp.py
import sys
import json

# Simulate MCP initialize request
request = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {
            "name": "cursor",
            "version": "1.0"
        }
    }
}

print(json.dumps(request))
sys.stdout.flush()

# Read response
response = sys.stdin.readline()
print(f"Response: {response}", file=sys.stderr)
```

Run: `python test_cursor_mcp.py < test_input.json`

## Next Steps

1. ✅ Configure MCP server in Cursor
2. ✅ Restart Cursor
3. ✅ Test with a simple prompt
4. ✅ Add more domains to allow list
5. ✅ Start using scraping tools in your projects!

## Tips

- **Keep server running:** The stdio server runs when Cursor needs it
- **Check logs:** If something fails, check Cursor's logs
- **Update config:** After changing `src/config.py`, restart Cursor
- **Multiple servers:** You can add multiple MCP servers in the config

Your MCP server is now ready to use with Cursor Desktop! 🚀


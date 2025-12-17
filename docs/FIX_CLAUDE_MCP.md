# Fix: MCP Server Not Showing in Claude Desktop

## ✅ Good News: Your Server Works!

The test shows your MCP server is working correctly. The issue is Claude Desktop not connecting to it.

## Step-by-Step Fix

### Step 1: Find Your Config File

Run this to find and check your config:

```bash
python check_claude_config.py
```

This will:
- Find where Claude Desktop config is located
- Check if it's valid JSON
- Verify your MCP server configuration

### Step 2: Common Issues & Fixes

#### Issue 1: Config File Doesn't Exist

**Solution:** Create it at:
```
C:\Users\mobol\AppData\Roaming\Claude\claude_desktop_config.json
```

Content:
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

#### Issue 2: Wrong Config Format

Claude Desktop might expect a different format. Try this alternative:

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

#### Issue 3: Claude Desktop Version

Some Claude Desktop versions might:
- Not support MCP servers yet
- Require enabling MCP in settings
- Use a different config location

**Check:**
1. Open Claude Desktop
2. Go to Settings (Ctrl+,)
3. Search for "MCP" or "Model Context Protocol"
4. See if there's a toggle or settings section

### Step 3: Verify Config Location

The config file should be at one of these locations:

**Windows:**
- `%APPDATA%\Claude\claude_desktop_config.json`
- `C:\Users\mobol\AppData\Roaming\Claude\claude_desktop_config.json`

**To check:**
1. Press `Win + R`
2. Type: `%APPDATA%\Claude`
3. Press Enter
4. Look for `claude_desktop_config.json`

### Step 4: Restart Claude Desktop Properly

1. **Close ALL Claude Desktop windows**
2. **Open Task Manager** (Ctrl+Shift+Esc)
3. **End any "Claude" or "Cursor" processes** (if you have Cursor too)
4. **Wait 10 seconds**
5. **Reopen Claude Desktop**

### Step 5: Check Claude Desktop Logs

1. Close Claude Desktop
2. Open: `%APPDATA%\Claude\logs\`
3. Open the most recent log file
4. Search for:
   - "mcp"
   - "web-scraping"
   - "error"
   - "failed"

Look for error messages about:
- File not found
- Python not found
- Import errors
- JSON parse errors

### Step 6: Alternative Config Format

If the standard format doesn't work, try this (some versions use different structure):

```json
{
  "mcp": {
    "servers": {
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
}
```

## Quick Test Checklist

Run these in order:

1. ✅ **Server works** - `python test_server_manual.py` (you already did this - ✅)
2. ⬜ **Config file exists** - Run `python check_claude_config.py`
3. ⬜ **Config is valid JSON** - Check with JSON validator
4. ⬜ **Paths are correct** - Verify file exists at that path
5. ⬜ **Claude Desktop restarted** - Fully closed and reopened
6. ⬜ **Check logs** - Look for errors in Claude Desktop logs

## If Still Not Working

### Option 1: Check Claude Desktop Version

Some older versions don't support MCP. Check:
- Help → About
- Make sure you have the latest version
- Update if needed

### Option 2: Use Cursor Instead

If Claude Desktop doesn't work, try Cursor Desktop (which you mentioned having):
- Cursor has better MCP support
- Use the same `mcp_stdio_server.py`
- Config location: `%APPDATA%\Cursor\User\globalStorage\cursor.mcp\settings.json`

### Option 3: Use HTTP Server Instead

If stdio doesn't work, try the HTTP server:

1. Keep `python main.py` running
2. Use HTTP-based config (if Claude supports it):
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

## Expected Result

When working, Claude Desktop should show:

"I have access to several types of tools:

**Web Scraping Tools**
- scrape_page - Scrape a web page...
- extract_links - Extract all links...
- extract_text - Extract structured text...

**Filesystem Tools**
- ... (default tools)"

## Next Steps

1. **Run:** `python check_claude_config.py`
2. **Share the output** - This will show what's wrong
3. **Fix the config** based on the output
4. **Restart Claude Desktop**
5. **Test again**

Your server is working perfectly - we just need to get Claude Desktop to connect to it! 🚀


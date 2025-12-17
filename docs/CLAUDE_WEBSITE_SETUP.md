# Using MCP Server with Claude.ai Website

This guide shows you how to use your MCP server with the Claude.ai website (web application).

## Important Note

The Claude.ai **website** doesn't directly support MCP servers like Claude Desktop does. However, there are several ways to use your MCP server with Claude.ai:

## Option 1: Browser Extension (Recommended)

Create a browser extension that bridges Claude.ai website with your MCP server.

### Simple Bookmarklet Approach

Create a bookmarklet that you can click while on Claude.ai:

```javascript
// Save this as a bookmark in your browser
javascript:(function(){
  const mcpUrl = 'http://localhost:8000';
  const prompt = prompt('What would you like to scrape? (e.g., "Scrape example.com")');
  if(prompt) {
    fetch(`${mcpUrl}/tools/call`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        name: 'scrape_page',
        arguments: {url: prompt.match(/https?:\/\/[^\s]+/)?.[0] || prompt}
      })
    })
    .then(r => r.json())
    .then(data => {
      const result = data.result || data;
      navigator.clipboard.writeText(JSON.stringify(result, null, 2));
      alert('Result copied to clipboard! Paste it in Claude.');
    });
  }
})();
```

## Option 2: Use Claude API with Your MCP Server

Since the website doesn't support MCP directly, use the Claude API in a custom interface that connects to your MCP server.

### Create a Web Interface

```html
<!DOCTYPE html>
<html>
<head>
    <title>Claude + MCP Web Scraping</title>
    <style>
        body { font-family: Arial; max-width: 900px; margin: 50px auto; padding: 20px; }
        #chat { height: 500px; overflow-y: auto; border: 1px solid #ddd; padding: 15px; margin-bottom: 20px; }
        .message { margin-bottom: 15px; padding: 10px; border-radius: 4px; }
        .user { background: #e3f2fd; }
        .assistant { background: #f1f8e9; }
        input { width: 70%; padding: 10px; }
        button { padding: 10px 20px; background: #1976d2; color: white; border: none; cursor: pointer; }
    </style>
</head>
<body>
    <h1>Claude + MCP Web Scraping</h1>
    <div id="chat"></div>
    <input type="text" id="userInput" placeholder="Ask Claude to scrape a page...">
    <button onclick="sendMessage()">Send</button>

    <script>
        const MCP_URL = 'http://localhost:8000';
        const ANTHROPIC_API_KEY = 'YOUR_API_KEY_HERE'; // Get from https://console.anthropic.com

        async function sendMessage() {
            const input = document.getElementById('userInput');
            const message = input.value;
            input.value = '';

            addMessage('user', message);

            try {
                // Get tools from MCP server
                const toolsRes = await fetch(`${MCP_URL}/tools`);
                const tools = await toolsRes.json();
                
                const claudeTools = tools.map(t => ({
                    name: t.name,
                    description: t.description,
                    input_schema: t.inputSchema
                }));

                // Call Claude API
                const response = await fetch('https://api.anthropic.com/v1/messages', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'x-api-key': ANTHROPIC_API_KEY,
                        'anthropic-version': '2023-06-01'
                    },
                    body: JSON.stringify({
                        model: 'claude-3-5-sonnet-20241022',
                        max_tokens: 1024,
                        tools: claudeTools,
                        messages: [{ role: 'user', content: message }]
                    })
                });

                const data = await response.json();

                // Handle tool use
                for (const content of data.content) {
                    if (content.type === 'tool_use') {
                        // Call MCP server
                        const toolRes = await fetch(`${MCP_URL}/tools/call`, {
                            method: 'POST',
                            headers: {'Content-Type': 'application/json'},
                            body: JSON.stringify({
                                name: content.name,
                                arguments: content.input
                            })
                        });
                        const toolResult = await toolRes.json();

                        // Continue conversation
                        const followUp = await fetch('https://api.anthropic.com/v1/messages', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json',
                                'x-api-key': ANTHROPIC_API_KEY,
                                'anthropic-version': '2023-06-01'
                            },
                            body: JSON.stringify({
                                model: 'claude-3-5-sonnet-20241022',
                                max_tokens: 1024,
                                tools: claudeTools,
                                messages: [
                                    { role: 'user', content: message },
                                    { role: 'assistant', content: data.content },
                                    {
                                        role: 'user',
                                        content: [{
                                            type: 'tool_result',
                                            tool_use_id: content.id,
                                            content: JSON.stringify(toolResult.result || toolResult)
                                        }]
                                    }
                                ]
                            })
                        });
                        const followUpData = await followUp.json();
                        addMessage('assistant', followUpData.content[0].text);
                        return;
                    }
                }

                addMessage('assistant', data.content[0].text);
            } catch (error) {
                addMessage('assistant', `Error: ${error.message}`);
            }
        }

        function addMessage(role, content) {
            const chat = document.getElementById('chat');
            const div = document.createElement('div');
            div.className = `message ${role}`;
            div.innerHTML = `<strong>${role}:</strong> ${content}`;
            chat.appendChild(div);
        }
    </script>
</body>
</html>
```

## Option 3: Manual Copy-Paste Workflow

Since you can't directly integrate, use this workflow:

1. **Scrape using your MCP server** (via API or client)
2. **Copy the results**
3. **Paste into Claude.ai website**

### Quick Scrape Script

```python
# quick_scrape.py
from mcp_client import MCPScrapingClient
import json

client = MCPScrapingClient()
url = input("Enter URL to scrape: ")

result = client.scrape_page(url)
print("\n" + "="*60)
print("SCRAPED CONTENT - Copy this and paste into Claude.ai:")
print("="*60)
print(f"\nTitle: {result['title']}")
print(f"\nDescription: {result['description']}")
print(f"\nText Content:\n{result['text_content'][:1000]}...")
print("\n" + "="*60)
print("\nFull JSON (for detailed analysis):")
print(json.dumps(result, indent=2))
```

Run: `python quick_scrape.py`, then copy results to Claude.ai

## Option 4: Browser Console Script

Use this in Claude.ai website's browser console (F12):

```javascript
// Run this in Claude.ai website console
async function scrapeForClaude(url) {
    const response = await fetch('http://localhost:8000/tools/call', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            name: 'scrape_page',
            arguments: {url: url}
        })
    });
    const data = await response.json();
    
    // Copy to clipboard
    const text = `Here's the scraped content from ${url}:\n\nTitle: ${data.result.title}\n\nDescription: ${data.result.description}\n\nContent: ${data.result.text_content.substring(0, 2000)}...`;
    navigator.clipboard.writeText(text);
    console.log('Content copied to clipboard! Paste it in Claude.');
    return data;
}

// Usage:
// scrapeForClaude('https://example.com')
```

## Option 5: Chrome Extension (Advanced)

Create a simple Chrome extension:

### manifest.json
```json
{
  "manifest_version": 3,
  "name": "MCP Scraper for Claude",
  "version": "1.0",
  "permissions": ["activeTab", "clipboardWrite"],
  "host_permissions": ["http://localhost:8000/*"],
  "action": {
    "default_popup": "popup.html"
  }
}
```

### popup.html
```html
<!DOCTYPE html>
<html>
<head>
    <style>
        body { width: 300px; padding: 15px; }
        input { width: 100%; padding: 8px; margin-bottom: 10px; }
        button { width: 100%; padding: 10px; background: #1976d2; color: white; border: none; cursor: pointer; }
    </style>
</head>
<body>
    <h3>MCP Scraper</h3>
    <input type="text" id="url" placeholder="Enter URL">
    <button onclick="scrape()">Scrape & Copy</button>
    <div id="status"></div>
    <script src="popup.js"></script>
</body>
</html>
```

### popup.js
```javascript
async function scrape() {
    const url = document.getElementById('url').value;
    const status = document.getElementById('status');
    status.textContent = 'Scraping...';
    
    try {
        const response = await fetch('http://localhost:8000/tools/call', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                name: 'scrape_page',
                arguments: {url: url}
            })
        });
        const data = await response.json();
        
        const text = `Scraped from ${url}:\n\nTitle: ${data.result.title}\n\n${data.result.text_content}`;
        await navigator.clipboard.writeText(text);
        status.textContent = '✅ Copied to clipboard!';
    } catch (error) {
        status.textContent = '❌ Error: ' + error.message;
    }
}
```

## Recommended Approach

For the **Claude.ai website**, I recommend:

1. **Use the web interface** (`frontend-example.html` already created)
   - It connects to your MCP server
   - Uses Claude API
   - Works like Claude.ai but with your scraping tools

2. **Or use the browser console script** (Option 4)
   - Quick and easy
   - No setup needed
   - Just paste results into Claude.ai

## Quick Start

1. **Make sure MCP server is running:**
   ```bash
   python main.py
   ```

2. **Open `frontend-example.html` in your browser**
   - Add your Anthropic API key
   - Start chatting with Claude + MCP tools

3. **Or use browser console on Claude.ai:**
   - Press F12
   - Paste the console script
   - Run: `scrapeForClaude('https://example.com')`
   - Paste results into Claude

## Summary

The Claude.ai **website** doesn't natively support MCP servers, but you can:
- ✅ Use the web interface (`frontend-example.html`)
- ✅ Use browser console scripts
- ✅ Create a browser extension
- ✅ Use manual copy-paste workflow

The easiest is using `frontend-example.html` - it gives you a Claude-like interface with your MCP scraping tools built in!


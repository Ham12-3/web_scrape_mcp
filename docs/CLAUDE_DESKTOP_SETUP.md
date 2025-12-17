# Connecting MCP Server to Claude Desktop

This guide shows you how to connect your MCP server to Claude Desktop (the desktop application) so you can use it directly in Claude.ai.

## Prerequisites

1. **Claude Desktop installed** - Download from https://claude.ai/download
2. **MCP Server running** - Your server should be running on `http://localhost:8000`

## Option 1: HTTP-Based MCP Server (Current Setup)

Claude Desktop supports HTTP-based MCP servers. However, we need to ensure our server follows the exact MCP protocol format.

### Step 1: Update Claude Desktop Configuration

1. **Find Claude Desktop config file location:**

   **Windows:**
   ```
   %APPDATA%\Claude\claude_desktop_config.json
   ```
   Or: `C:\Users\YourUsername\AppData\Roaming\Claude\claude_desktop_config.json`

   **macOS:**
   ```
   ~/Library/Application Support/Claude/claude_desktop_config.json
   ```

   **Linux:**
   ```
   ~/.config/Claude/claude_desktop_config.json
   ```

2. **Create or edit the config file:**

   If the file doesn't exist, create it. Add your MCP server configuration:

```json
{
  "mcpServers": {
    "web-scraping": {
      "command": "python",
      "args": [
        "-m",
        "mcp_server_stdio"
      ],
      "env": {}
    }
  }
}
```

**However**, Claude Desktop typically expects **stdio-based** MCP servers (command-line programs), not HTTP servers. So we need to create a bridge.

## Option 2: Create stdio-based MCP Server Wrapper

Since Claude Desktop expects stdio-based servers, we'll create a wrapper that:
1. Communicates via stdin/stdout (for Claude Desktop)
2. Forwards requests to our HTTP server

### Create the stdio wrapper:

```python
# mcp_stdio_bridge.py
"""stdio-based MCP server bridge that connects to HTTP MCP server."""

import sys
import json
import requests
from typing import Any, Dict

MCP_SERVER_URL = "http://localhost:8000"

def send_request(method: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
    """Send request to HTTP MCP server."""
    try:
        response = requests.post(
            f"{MCP_SERVER_URL}/mcp",
            json={"method": method, "params": params or {}},
            timeout=60
        )
        return response.json()
    except Exception as e:
        return {"error": {"code": -1, "message": str(e)}}

def handle_request(request: Dict[str, Any]) -> Dict[str, Any]:
    """Handle MCP protocol request."""
    method = request.get("method")
    params = request.get("params", {})
    
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": request.get("id"),
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "serverInfo": {
                    "name": "web-scraping-mcp",
                    "version": "1.0.0"
                }
            }
        }
    
    elif method == "tools/list":
        # Get tools from HTTP server
        tools_response = requests.get(f"{MCP_SERVER_URL}/tools")
        tools = tools_response.json()
        
        return {
            "jsonrpc": "2.0",
            "id": request.get("id"),
            "result": {
                "tools": [
                    {
                        "name": tool["name"],
                        "description": tool["description"],
                        "inputSchema": tool["inputSchema"]
                    }
                    for tool in tools
                ]
            }
        }
    
    elif method == "tools/call":
        # Call tool on HTTP server
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        response = requests.post(
            f"{MCP_SERVER_URL}/tools/call",
            json={"name": tool_name, "arguments": arguments},
            timeout=60
        )
        result = response.json()
        
        if result.get("isError"):
            return {
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "error": {
                    "code": -1,
                    "message": result.get("error", {}).get("message", "Unknown error")
                }
            }
        
        return {
            "jsonrpc": "2.0",
            "id": request.get("id"),
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(result.get("result", {}), indent=2)
                    }
                ]
            }
        }
    
    else:
        return {
            "jsonrpc": "2.0",
            "id": request.get("id"),
            "error": {
                "code": -32601,
                "message": f"Method not found: {method}"
            }
        }

def main():
    """Main stdio loop for MCP protocol."""
    # Read from stdin, write to stdout
    for line in sys.stdin:
        try:
            request = json.loads(line.strip())
            response = handle_request(request)
            print(json.dumps(response))
            sys.stdout.flush()
        except json.JSONDecodeError:
            continue
        except Exception as e:
            error_response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32700,
                    "message": f"Parse error: {str(e)}"
                }
            }
            print(json.dumps(error_response))
            sys.stdout.flush()

if __name__ == "__main__":
    main()
```

### Update Claude Desktop Config:

```json
{
  "mcpServers": {
    "web-scraping": {
      "command": "python",
      "args": [
        "C:\\Users\\mobol\\Downloads\\web_scrape_mcp\\mcp_stdio_bridge.py"
      ],
      "env": {}
    }
  }
}
```

**Note:** Use the full path to `mcp_stdio_bridge.py`

## Option 3: Full stdio-based MCP Server (Recommended)

Create a proper stdio-based MCP server that Claude Desktop can use directly:

```python
# mcp_stdio_server.py
"""Full stdio-based MCP server for Claude Desktop."""

import sys
import json
import asyncio
from src.config import load_config
from src.scraper import ScrapingEngine
from src.tools import ScrapePageTool, ExtractLinksTool, ExtractTextTool

class StdioMCPServer:
    """stdio-based MCP server."""
    
    def __init__(self):
        self.config = load_config()
        self.scraper = ScrapingEngine(self.config)
        self.tools = {
            "scrape_page": ScrapePageTool(self.config, self.scraper),
            "extract_links": ExtractLinksTool(self.config, self.scraper),
            "extract_text": ExtractTextTool(self.config, self.scraper)
        }
    
    def handle_request(self, request: dict) -> dict:
        """Handle MCP protocol request."""
        method = request.get("method")
        params = request.get("params", {})
        request_id = request.get("id")
        
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "tools": {}
                    },
                    "serverInfo": {
                        "name": "web-scraping-mcp",
                        "version": "1.0.0"
                    }
                }
            }
        
        elif method == "tools/list":
            tools = []
            for name, tool_handler in self.tools.items():
                if name == "scrape_page":
                    tools.append({
                        "name": "scrape_page",
                        "description": "Scrape a web page and return cleaned DOM snapshot with metadata",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "url": {"type": "string", "description": "URL to scrape"},
                                "timeout": {"type": "integer", "description": "Timeout in seconds"},
                                "user_agent_type": {"type": "string", "enum": ["default", "mobile", "bot"]}
                            },
                            "required": ["url"]
                        }
                    })
                elif name == "extract_links":
                    tools.append({
                        "name": "extract_links",
                        "description": "Extract all links from a page, deduplicated and normalized",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "url": {"type": "string", "description": "URL to extract links from"},
                                "domain_filter": {"type": "string", "description": "Optional domain filter"}
                            },
                            "required": ["url"]
                        }
                    })
                elif name == "extract_text":
                    tools.append({
                        "name": "extract_text",
                        "description": "Extract structured text content based on extraction intent",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "url": {"type": "string", "description": "URL to extract from"},
                                "extraction_intent": {
                                    "type": "string",
                                    "enum": ["pricing", "product_features", "headings", "text"],
                                    "description": "Extraction intent"
                                }
                            },
                            "required": ["url", "extraction_intent"]
                        }
                    })
            
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {"tools": tools}
            }
        
        elif method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            
            if tool_name not in self.tools:
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32601,
                        "message": f"Tool not found: {tool_name}"
                    }
                }
            
            try:
                tool = self.tools[tool_name]
                result = tool.execute(**arguments)
                
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(result, indent=2)
                            }
                        ]
                    }
                }
            except Exception as e:
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -1,
                        "message": str(e)
                    }
                }
        
        else:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}"
                }
            }
    
    def run(self):
        """Run stdio server."""
        for line in sys.stdin:
            try:
                request = json.loads(line.strip())
                response = self.handle_request(request)
                print(json.dumps(response))
                sys.stdout.flush()
            except json.JSONDecodeError:
                continue
            except Exception as e:
                error_response = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {
                        "code": -32700,
                        "message": f"Parse error: {str(e)}"
                    }
                }
                print(json.dumps(error_response))
                sys.stdout.flush()

if __name__ == "__main__":
    server = StdioMCPServer()
    server.run()
```

## Configuration Steps

### 1. Create the stdio server file

Save one of the options above as `mcp_stdio_server.py` in your project root.

### 2. Update Claude Desktop Config

**Windows path:** `C:\Users\mobol\AppData\Roaming\Claude\claude_desktop_config.json`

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
- Use **full absolute paths**
- Use **double backslashes** (`\\`) in Windows paths
- Make sure Python is in your PATH

### 3. Restart Claude Desktop

Close and reopen Claude Desktop for changes to take effect.

### 4. Verify Connection

1. Open Claude Desktop
2. Check if you see "web-scraping" in the MCP servers list
3. Try asking: "Scrape example.com and tell me what's on it"

## Troubleshooting

### Server not appearing in Claude Desktop

1. **Check config file location** - Make sure you're editing the right file
2. **Check Python path** - Verify Python is accessible: `python --version`
3. **Check file paths** - Use absolute paths, not relative
4. **Check JSON syntax** - Validate your JSON config

### Tools not working

1. **Check server logs** - Look for error messages
2. **Test server directly:**
   ```bash
   python mcp_stdio_server.py
   ```
   (It will wait for stdin input)

3. **Verify domain allow list** - Make sure domains are in `src/config.py`

### Connection errors

1. **Check Python environment** - Make sure all dependencies are installed
2. **Check PYTHONPATH** - May need to set in config `env` section
3. **Check file permissions** - Make sure Claude Desktop can read the files

## Testing

Once configured, test in Claude Desktop:

1. **List available tools:**
   "What tools do you have available?"

2. **Scrape a page:**
   "Scrape example.com and summarize the content"

3. **Extract links:**
   "Extract all links from example.com"

4. **Extract headings:**
   "Get the headings from example.com"

Claude will automatically use the MCP tools!

## Next Steps

- Add more domains to your allow list in `src/config.py`
- Customize rate limits and caching
- Add more tools to the MCP server

Your MCP server is now connected to Claude Desktop! 🎉


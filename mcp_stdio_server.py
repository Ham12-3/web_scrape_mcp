"""Full stdio-based MCP server for Claude Desktop."""

import sys
import json

_TOOL_DEFINITIONS = [
    {
        "name": "scrape_page",
        "description": "Scrape a web page and return cleaned DOM snapshot with metadata",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to scrape"},
                "timeout": {
                    "type": "integer",
                    "description": "Optional timeout in seconds",
                    "default": 30,
                },
                "user_agent_type": {
                    "type": "string",
                    "enum": ["default", "mobile", "bot"],
                    "description": "Optional user agent type",
                    "default": "default",
                },
            },
            "required": ["url"],
        },
    },
    {
        "name": "extract_links",
        "description": "Extract all links from a page, deduplicated and normalized",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to extract links from"},
                "domain_filter": {
                    "type": "string",
                    "description": "Optional domain to filter links (default: same domain as URL)",
                },
            },
            "required": ["url"],
        },
    },
    {
        "name": "extract_text",
        "description": "Extract structured text content based on extraction intent",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to extract from"},
                "extraction_intent": {
                    "type": "string",
                    "enum": ["pricing", "product_features", "headings", "text"],
                    "description": "Intent for extraction: pricing, product_features, headings, or text",
                },
            },
            "required": ["url", "extraction_intent"],
        },
    },
]


class StdioMCPServer:
    """stdio-based MCP server for Claude Desktop."""
    
    def __init__(self):
        """Initialize the stdio MCP server."""
        self._config = None
        self._scraper = None
        self._tools = None

    def _ensure_tools(self):
        if self._tools is not None:
            return
        from src.config import load_config
        from src.scraper import ScrapingEngine
        from src.tools import ScrapePageTool, ExtractLinksTool, ExtractTextTool

        self._config = load_config()
        self._scraper = ScrapingEngine(self._config)
        self._tools = {
            "scrape_page": ScrapePageTool(self._config, self._scraper),
            "extract_links": ExtractLinksTool(self._config, self._scraper),
            "extract_text": ExtractTextTool(self._config, self._scraper),
        }
    
    def handle_request(self, request):
        """Handle MCP protocol request."""
        if not isinstance(request, dict):
            return None

        method = request.get("method")
        params = request.get("params", {})
        request_id = request.get("id")

        if request_id is None:
            return None
        
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": params.get("protocolVersion") or "2024-11-05",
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
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {"tools": _TOOL_DEFINITIONS}
            }
        
        elif method == "tools/call":
            self._ensure_tools()
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            
            if tool_name not in self._tools:
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32601,
                        "message": f"Tool not found: {tool_name}"
                    }
                }
            
            try:
                tool = self._tools[tool_name]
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
        """Run stdio server - reads from stdin, writes to stdout."""
        for line in sys.stdin:
            try:
                if not line.strip():
                    continue
                    
                request = json.loads(line.strip())
                response = self.handle_request(request)
                
                if response is not None:
                    try:
                        sys.stdout.write(json.dumps(response) + "\n")
                        sys.stdout.flush()
                    except BrokenPipeError:
                        return
            except json.JSONDecodeError as e:
                sys.stderr.write(f"JSON Parse Error: {e}\n")
                sys.stderr.flush()
                 
            except Exception as e:
                sys.stderr.write(f"Internal Error: {e}\n")
                sys.stderr.flush()


if __name__ == "__main__":
    server = StdioMCPServer()
    server.run()


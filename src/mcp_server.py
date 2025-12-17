"""MCP Server implementation with tool discovery and structured calls."""

from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from src.config import load_config, ServerConfig
from src.scraper import ScrapingEngine
from src.tools import ScrapePageTool, ExtractLinksTool, ExtractTextTool
from src.errors import ScrapingError, ErrorCodes


# Request/Response models for MCP protocol
class ToolCall(BaseModel):
    """MCP tool call request."""
    name: str = Field(..., description="Name of the tool to call")
    arguments: Dict[str, Any] = Field(..., description="Tool arguments")


class ToolDefinition(BaseModel):
    """MCP tool definition."""
    name: str = Field(..., description="Tool name")
    description: str = Field(..., description="Tool description")
    inputSchema: Dict[str, Any] = Field(..., description="JSON schema for tool inputs")


class ToolResult(BaseModel):
    """MCP tool result."""
    content: List[Dict[str, Any]] = Field(..., description="Tool result content")
    isError: bool = Field(default=False, description="Whether the result is an error")


class MCPRequest(BaseModel):
    """MCP protocol request."""
    method: str = Field(..., description="MCP method name")
    params: Optional[Dict[str, Any]] = Field(default=None, description="Method parameters")


class MCPServer:
    """MCP Server implementation."""
    
    def __init__(self):
        """Initialize the MCP server."""
        self.config = load_config()
        self.scraper = ScrapingEngine(self.config)
        self.app = FastAPI(title="Web Scraping MCP Server", version="1.0.0")
        
        # Enable CORS for frontend integration
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # In production, specify your frontend URL
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Initialize tools
        self.tools = {
            "scrape_page": ScrapePageTool(self.config, self.scraper),
            "extract_links": ExtractLinksTool(self.config, self.scraper),
            "extract_text": ExtractTextTool(self.config, self.scraper)
        }
        
        # Register routes
        self._register_routes()
    
    def _register_routes(self):
        """Register FastAPI routes."""
        
        @self.app.get("/health")
        async def health():
            """Health check endpoint."""
            return {"status": "healthy", "version": "1.0.0"}
        
        @self.app.get("/tools", response_model=List[ToolDefinition])
        async def list_tools():
            """List all available tools (MCP tool discovery)."""
            return [
                ToolDefinition(
                    name="scrape_page",
                    description="Scrape a web page and return cleaned DOM snapshot with metadata",
                    inputSchema={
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
                ),
                ToolDefinition(
                    name="extract_links",
                    description="Extract all links from a page, deduplicated and normalized",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "url": {
                                "type": "string",
                                "description": "URL to extract links from"
                            },
                            "domain_filter": {
                                "type": "string",
                                "description": "Optional domain to filter links (default: same domain as URL)"
                            }
                        },
                        "required": ["url"]
                    }
                ),
                ToolDefinition(
                    name="extract_text",
                    description="Extract structured text content based on extraction intent",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "url": {
                                "type": "string",
                                "description": "URL to extract from"
                            },
                            "extraction_intent": {
                                "type": "string",
                                "enum": ["pricing", "product_features", "headings", "text"],
                                "description": "Intent for extraction: pricing, product_features, headings, or text"
                            }
                        },
                        "required": ["url", "extraction_intent"]
                    }
                )
            ]
        
        @self.app.post("/tools/call")
        async def call_tool(tool_call: ToolCall):
            """Call a tool (MCP tool execution)."""
            tool_name = tool_call.name
            arguments = tool_call.arguments
            
            if tool_name not in self.tools:
                return JSONResponse(
                    status_code=400,
                    content={
                        "error_code": ErrorCodes.INVALID_INTENT,
                        "message": f"Unknown tool: {tool_name}",
                        "available_tools": list(self.tools.keys())
                    }
                )
            
            try:
                tool = self.tools[tool_name]
                result = tool.execute(**arguments)
                
                return {
                    "content": [{
                        "type": "text",
                        "text": str(result)
                    }],
                    "isError": False,
                    "result": result
                }
            except ScrapingError as e:
                return JSONResponse(
                    status_code=400,
                    content={
                        "content": [{
                            "type": "text",
                            "text": f"Error: {e.error_code} - {e.message}"
                        }],
                        "isError": True,
                        "error": e.dict()
                    }
                )
            except Exception as e:
                return JSONResponse(
                    status_code=500,
                    content={
                        "content": [{
                            "type": "text",
                            "text": f"Unexpected error: {str(e)}"
                        }],
                        "isError": True,
                        "error": {
                            "error_code": "INTERNAL_ERROR",
                            "message": str(e)
                        }
                    }
                )
        
        @self.app.post("/mcp")
        async def mcp_request(request: MCPRequest):
            """Handle MCP protocol requests."""
            method = request.method
            params = request.params or {}
            
            if method == "tools/list":
                tools = await list_tools()
                return {"tools": [tool.dict() for tool in tools]}
            
            elif method == "tools/call":
                tool_call = ToolCall(**params)
                result = await call_tool(tool_call)
                # If it's a JSONResponse, extract the content
                if isinstance(result, JSONResponse):
                    return result
                return result
            
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unknown MCP method: {method}"
                )
    
    def cleanup(self):
        """Clean up resources."""
        self.scraper.cleanup()


# Global server instance
_server: Optional[MCPServer] = None


def get_server() -> MCPServer:
    """Get the global MCP server instance."""
    global _server
    if _server is None:
        _server = MCPServer()
    return _server


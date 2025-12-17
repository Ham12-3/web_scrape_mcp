"""Main entry point for the Web Scraping MCP Server."""

import uvicorn
from src.mcp_server import get_server


def main():
    """Run the MCP server."""
    server = get_server()
    
    try:
        # Run the FastAPI server
        uvicorn.run(
            server.app,
            host="0.0.0.0",
            port=8000,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        server.cleanup()


if __name__ == "__main__":
    main()


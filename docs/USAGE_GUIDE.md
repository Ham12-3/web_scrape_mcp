# How to Use the MCP Server

This guide shows you how to actually **use** the MCP server in real applications and integrate it with AI models.

## Table of Contents

1. [Quick Start](#quick-start)
2. [Using with Python](#using-with-python)
3. [Using with AI Models](#using-with-ai-models)
4. [Integration Examples](#integration-examples)
5. [Common Use Cases](#common-use-cases)
6. [Best Practices](#best-practices)

## Quick Start

### Step 1: Start the Server

```bash
python main.py
```

The server runs on `http://localhost:8000`

### Step 2: Make Your First Request

```python
import requests

# Scrape a page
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
print(result["result"]["title"])  # "Example Domain"
```

That's it! You're using the MCP server.

## Using with Python

### Basic Client Class

Create a reusable client:

```python
import requests
from typing import Dict, Any, Optional

class MCPScrapingClient:
    """Client for interacting with the MCP Web Scraping Server."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
    
    def list_tools(self) -> list:
        """List all available tools."""
        response = requests.get(f"{self.base_url}/tools")
        return response.json()
    
    def scrape_page(
        self,
        url: str,
        timeout: Optional[int] = None,
        user_agent_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """Scrape a web page."""
        arguments = {"url": url}
        if timeout:
            arguments["timeout"] = timeout
        if user_agent_type:
            arguments["user_agent_type"] = user_agent_type
        
        response = requests.post(
            f"{self.base_url}/tools/call",
            json={"name": "scrape_page", "arguments": arguments}
        )
        result = response.json()
        
        if result.get("isError"):
            raise Exception(f"Error: {result['error']['message']}")
        
        return result["result"]
    
    def extract_links(
        self,
        url: str,
        domain_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """Extract links from a page."""
        arguments = {"url": url}
        if domain_filter:
            arguments["domain_filter"] = domain_filter
        
        response = requests.post(
            f"{self.base_url}/tools/call",
            json={"name": "extract_links", "arguments": arguments}
        )
        result = response.json()
        
        if result.get("isError"):
            raise Exception(f"Error: {result['error']['message']}")
        
        return result["result"]
    
    def extract_text(
        self,
        url: str,
        extraction_intent: str
    ) -> Dict[str, Any]:
        """Extract structured text based on intent."""
        response = requests.post(
            f"{self.base_url}/tools/call",
            json={
                "name": "extract_text",
                "arguments": {
                    "url": url,
                    "extraction_intent": extraction_intent
                }
            }
        )
        result = response.json()
        
        if result.get("isError"):
            raise Exception(f"Error: {result['error']['message']}")
        
        return result["result"]

# Usage
client = MCPScrapingClient()

# Scrape a page
page = client.scrape_page("https://example.com")
print(f"Title: {page['title']}")
print(f"Text: {page['text_content'][:100]}...")

# Extract links
links = client.extract_links("https://example.com")
print(f"Found {links['count']} links")

# Extract headings
headings = client.extract_text("https://example.com", "headings")
for heading in headings["data"]:
    print(f"H{heading['level']}: {heading['text']}")
```

### Practical Example: Web Content Analyzer

```python
from mcp_client import MCPScrapingClient

class WebContentAnalyzer:
    """Analyze web content using MCP server."""
    
    def __init__(self):
        self.client = MCPScrapingClient()
    
    def analyze_page(self, url: str) -> dict:
        """Comprehensive page analysis."""
        analysis = {
            "url": url,
            "metadata": {},
            "content": {},
            "links": {},
            "structure": {}
        }
        
        # Get page content
        page = self.client.scrape_page(url)
        analysis["metadata"] = {
            "title": page["title"],
            "description": page["description"],
            "content_length": page["content_length"]
        }
        
        # Extract text
        text_data = self.client.extract_text(url, "text")
        analysis["content"]["text"] = text_data["data"]["text"]
        
        # Extract headings
        headings_data = self.client.extract_text(url, "headings")
        analysis["structure"]["headings"] = headings_data["data"]
        
        # Extract links
        links_data = self.client.extract_links(url)
        analysis["links"] = {
            "count": links_data["count"],
            "urls": [link["url"] for link in links_data["links"]]
        }
        
        return analysis

# Use it
analyzer = WebContentAnalyzer()
result = analyzer.analyze_page("https://example.com")
print(f"Page: {result['metadata']['title']}")
print(f"Headings: {len(result['structure']['headings'])}")
print(f"Links: {result['links']['count']}")
```

## Using with AI Models

### Integration with OpenAI/Anthropic

The MCP server is designed to work with AI models that support function calling or tool use.

#### Pattern 1: Direct API Integration

```python
import requests
import openai

class AIScrapingAssistant:
    """AI assistant that can scrape web pages."""
    
    def __init__(self, mcp_url: str = "http://localhost:8000"):
        self.mcp_url = mcp_url
        self.client = openai.OpenAI()  # or Anthropic client
    
    def get_tools_for_ai(self) -> list:
        """Get tool definitions formatted for AI model."""
        response = requests.get(f"{self.mcp_url}/tools")
        tools = response.json()
        
        # Format for OpenAI function calling
        formatted_tools = []
        for tool in tools:
            formatted_tools.append({
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["inputSchema"]
                }
            })
        
        return formatted_tools
    
    def chat_with_scraping(self, user_message: str) -> str:
        """Chat with AI that can use scraping tools."""
        tools = self.get_tools_for_ai()
        
        # Initial chat
        response = self.client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "user", "content": user_message}
            ],
            tools=tools,
            tool_choice="auto"
        )
        
        message = response.choices[0].message
        
        # Handle tool calls
        if message.tool_calls:
            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)
                
                # Call MCP server
                mcp_response = requests.post(
                    f"{self.mcp_url}/tools/call",
                    json={
                        "name": tool_name,
                        "arguments": arguments
                    }
                )
                result = mcp_response.json()
                
                # Add tool result to conversation
                # Continue chat with tool results...
        
        return message.content

# Usage
assistant = AIScrapingAssistant()
response = assistant.chat_with_scraping(
    "What's the title of example.com?"
)
print(response)
```

#### Pattern 2: MCP Protocol Integration

For AI models that support MCP protocol directly:

```python
import requests

def mcp_tools_list(mcp_url: str) -> dict:
    """Get tools using MCP protocol."""
    response = requests.post(
        f"{mcp_url}/mcp",
        json={
            "method": "tools/list",
            "params": {}
        }
    )
    return response.json()

def mcp_tool_call(mcp_url: str, tool_name: str, arguments: dict) -> dict:
    """Call tool using MCP protocol."""
    response = requests.post(
        f"{mcp_url}/mcp",
        json={
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            }
        }
    )
    return response.json()

# Usage
tools = mcp_tools_list("http://localhost:8000")
result = mcp_tool_call(
    "http://localhost:8000",
    "scrape_page",
    {"url": "https://example.com"}
)
```

### Integration with LangChain

```python
from langchain.tools import Tool
from langchain.agents import initialize_agent, AgentType
from langchain.llms import OpenAI

class MCPLangChainTool:
    """LangChain tool wrapper for MCP server."""
    
    def __init__(self, mcp_url: str = "http://localhost:8000"):
        self.mcp_url = mcp_url
    
    def scrape_page_tool(self, url: str) -> str:
        """Scrape a web page."""
        response = requests.post(
            f"{self.mcp_url}/tools/call",
            json={
                "name": "scrape_page",
                "arguments": {"url": url}
            }
        )
        result = response.json()
        if result.get("isError"):
            return f"Error: {result['error']['message']}"
        return result["result"]["text_content"]
    
    def get_tools(self) -> list:
        """Get LangChain tools."""
        return [
            Tool(
                name="scrape_page",
                func=self.scrape_page_tool,
                description="Scrape a web page and return clean text content"
            )
        ]

# Usage
llm = OpenAI(temperature=0)
mcp_tool = MCPLangChainTool()
tools = mcp_tool.get_tools()

agent = initialize_agent(
    tools,
    llm,
    agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    verbose=True
)

response = agent.run("What's on example.com?")
print(response)
```

## Integration Examples

### Example 1: Content Monitoring Bot

```python
from mcp_client import MCPScrapingClient
import time
from datetime import datetime

class ContentMonitor:
    """Monitor web content for changes."""
    
    def __init__(self, urls: list):
        self.client = MCPScrapingClient()
        self.urls = urls
        self.last_content = {}
    
    def check_for_changes(self) -> list:
        """Check all URLs for content changes."""
        changes = []
        
        for url in self.urls:
            try:
                # Get current content
                page = self.client.scrape_page(url)
                current_text = page["text_content"][:500]  # First 500 chars
                
                # Compare with last known content
                if url in self.last_content:
                    if current_text != self.last_content[url]:
                        changes.append({
                            "url": url,
                            "timestamp": datetime.now().isoformat(),
                            "title": page["title"]
                        })
                
                # Update last known content
                self.last_content[url] = current_text
                
            except Exception as e:
                print(f"Error checking {url}: {e}")
        
        return changes
    
    def monitor(self, interval: int = 300):
        """Monitor continuously."""
        while True:
            changes = self.check_for_changes()
            if changes:
                print(f"Found {len(changes)} changes!")
                for change in changes:
                    print(f"  - {change['url']}: {change['title']}")
            
            time.sleep(interval)

# Usage
monitor = ContentMonitor([
    "https://example.com",
    "https://news.example.com"
])
monitor.monitor(interval=300)  # Check every 5 minutes
```

### Example 2: Link Crawler

```python
from mcp_client import MCPScrapingClient
from collections import deque

class LinkCrawler:
    """Crawl a website following links."""
    
    def __init__(self, start_url: str, max_depth: int = 2):
        self.client = MCPScrapingClient()
        self.start_url = start_url
        self.max_depth = max_depth
        self.visited = set()
        self.results = []
    
    def crawl(self) -> list:
        """Crawl the website."""
        queue = deque([(self.start_url, 0)])
        
        while queue:
            url, depth = queue.popleft()
            
            if url in self.visited or depth > self.max_depth:
                continue
            
            self.visited.add(url)
            
            try:
                # Scrape page
                page = self.client.scrape_page(url)
                self.results.append({
                    "url": url,
                    "title": page["title"],
                    "depth": depth
                })
                
                # Get links if not at max depth
                if depth < self.max_depth:
                    links_data = self.client.extract_links(url)
                    for link in links_data["links"]:
                        if link["url"] not in self.visited:
                            queue.append((link["url"], depth + 1))
                
            except Exception as e:
                print(f"Error crawling {url}: {e}")
        
        return self.results

# Usage
crawler = LinkCrawler("https://example.com", max_depth=2)
pages = crawler.crawl()
print(f"Crawled {len(pages)} pages")
for page in pages:
    print(f"  [{page['depth']}] {page['title']}")
```

### Example 3: Price Tracker

```python
from mcp_client import MCPScrapingClient
import json

class PriceTracker:
    """Track prices from product pages."""
    
    def __init__(self):
        self.client = MCPScrapingClient()
        self.price_history = {}
    
    def check_price(self, url: str) -> dict:
        """Check current price."""
        try:
            # Extract pricing information
            result = self.client.extract_text(url, "pricing")
            prices = result["data"].get("prices", [])
            
            if prices:
                # Get lowest price
                lowest = min(prices, key=lambda x: x["amount"])
                return {
                    "url": url,
                    "price": lowest["amount"],
                    "currency": lowest["currency"],
                    "timestamp": datetime.now().isoformat()
                }
        except Exception as e:
            print(f"Error checking price: {e}")
        
        return None
    
    def track(self, urls: list) -> list:
        """Track prices for multiple URLs."""
        results = []
        for url in urls:
            price_info = self.check_price(url)
            if price_info:
                results.append(price_info)
                
                # Compare with history
                if url in self.price_history:
                    old_price = self.price_history[url]["price"]
                    if price_info["price"] < old_price:
                        print(f"💰 Price dropped for {url}!")
                        print(f"   {old_price} → {price_info['price']}")
                
                self.price_history[url] = price_info
        
        return results

# Usage
tracker = PriceTracker()
products = [
    "https://example.com/product1",
    "https://example.com/product2"
]
prices = tracker.track(products)
```

## Common Use Cases

### Use Case 1: Research Assistant

```python
def research_topic(topic: str, urls: list) -> str:
    """Research a topic by scraping multiple URLs."""
    client = MCPScrapingClient()
    research_data = []
    
    for url in urls:
        try:
            # Get page content
            page = client.scrape_page(url)
            
            # Extract headings for structure
            headings = client.extract_text(url, "headings")
            
            research_data.append({
                "url": url,
                "title": page["title"],
                "content": page["text_content"],
                "headings": [h["text"] for h in headings["data"]]
            })
        except Exception as e:
            print(f"Error researching {url}: {e}")
    
    # Combine research
    summary = f"Research on {topic}:\n\n"
    for data in research_data:
        summary += f"## {data['title']}\n"
        summary += f"Source: {data['url']}\n\n"
        summary += data["content"][:500] + "...\n\n"
    
    return summary
```

### Use Case 2: Content Aggregator

```python
def aggregate_content(urls: list) -> dict:
    """Aggregate content from multiple sources."""
    client = MCPScrapingClient()
    aggregated = {
        "articles": [],
        "total_links": 0,
        "headings": []
    }
    
    for url in urls:
        try:
            page = client.scrape_page(url)
            links = client.extract_links(url)
            headings = client.extract_text(url, "headings")
            
            aggregated["articles"].append({
                "url": url,
                "title": page["title"],
                "snippet": page["text_content"][:200]
            })
            aggregated["total_links"] += links["count"]
            aggregated["headings"].extend([h["text"] for h in headings["data"]])
        except Exception as e:
            print(f"Error aggregating {url}: {e}")
    
    return aggregated
```

### Use Case 3: SEO Analyzer

```python
def analyze_seo(url: str) -> dict:
    """Analyze SEO elements of a page."""
    client = MCPScrapingClient()
    
    page = client.scrape_page(url)
    headings = client.extract_text(url, "headings")
    links = client.extract_links(url)
    
    # Analyze structure
    h1_count = sum(1 for h in headings["data"] if h["level"] == 1)
    h2_count = sum(1 for h in headings["data"] if h["level"] == 2)
    
    return {
        "url": url,
        "title": page["title"],
        "title_length": len(page["title"]),
        "description": page["description"],
        "description_length": len(page["description"]),
        "headings": {
            "h1": h1_count,
            "h2": h2_count,
            "total": len(headings["data"])
        },
        "links": {
            "internal": links["count"],
            "external": 0  # Would need additional logic
        },
        "content_length": page["content_length"]
    }
```

## Best Practices

### 1. Error Handling

Always handle errors gracefully:

```python
def safe_scrape(client, url: str) -> dict:
    """Safely scrape with error handling."""
    try:
        return client.scrape_page(url)
    except Exception as e:
        return {
            "error": str(e),
            "url": url
        }
```

### 2. Rate Limiting

Respect rate limits:

```python
import time

def scrape_with_delay(client, urls: list, delay: int = 1):
    """Scrape with delay between requests."""
    results = []
    for url in urls:
        result = client.scrape_page(url)
        results.append(result)
        time.sleep(delay)  # Wait between requests
    return results
```

### 3. Caching

The server caches results, but you can also cache on the client side:

```python
from functools import lru_cache

@lru_cache(maxsize=100)
def cached_scrape(client, url: str):
    """Client-side caching."""
    return client.scrape_page(url)
```

### 4. Batch Processing

Process multiple URLs efficiently:

```python
from concurrent.futures import ThreadPoolExecutor

def batch_scrape(urls: list, max_workers: int = 5) -> list:
    """Scrape multiple URLs in parallel."""
    client = MCPScrapingClient()
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = executor.map(client.scrape_page, urls)
    
    return list(results)
```

### 5. Configuration

Make the client configurable:

```python
import os

class ConfigurableMCPClient(MCPScrapingClient):
    """Configurable MCP client."""
    
    def __init__(self):
        mcp_url = os.getenv("MCP_SERVER_URL", "http://localhost:8000")
        super().__init__(mcp_url)
```

## Next Steps

1. **Start the server**: `python main.py`
2. **Choose your integration**: Python client, AI model, or direct API
3. **Build your application**: Use the examples above as starting points
4. **Monitor usage**: Check `audit.log` for request history

The MCP server is ready to use - just start it and make requests!


# Integrating MCP Server with Claude in Frontend

This guide shows you how to connect your MCP server to Claude (Anthropic) in a frontend application.

## Server Status

✅ Your server is running on `http://localhost:8000`

## Option 1: Direct API Integration (Recommended for Frontend)

### Step 1: Create a Frontend Client

Create a JavaScript/TypeScript client that connects to your MCP server:

```javascript
// mcp-client.js
class MCPClient {
    constructor(baseUrl = 'http://localhost:8000') {
        this.baseUrl = baseUrl;
    }

    async listTools() {
        const response = await fetch(`${this.baseUrl}/tools`);
        return await response.json();
    }

    async callTool(toolName, arguments_) {
        const response = await fetch(`${this.baseUrl}/tools/call`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                name: toolName,
                arguments: arguments_
            })
        });
        return await response.json();
    }

    async scrapePage(url, timeout = 30) {
        return await this.callTool('scrape_page', { url, timeout });
    }

    async extractLinks(url, domainFilter = null) {
        const args = { url };
        if (domainFilter) args.domain_filter = domainFilter;
        return await this.callTool('extract_links', args);
    }

    async extractText(url, intent) {
        return await this.callTool('extract_text', {
            url,
            extraction_intent: intent
        });
    }
}
```

### Step 2: Integrate with Claude API

```javascript
// claude-integration.js
import Anthropic from '@anthropic-ai/sdk';

const anthropic = new Anthropic({
    apiKey: 'your-api-key-here' // Get from https://console.anthropic.com
});

const mcpClient = new MCPClient('http://localhost:8000');

async function chatWithClaudeAndScraping(userMessage) {
    // First, get available tools from MCP server
    const tools = await mcpClient.listTools();
    
    // Format tools for Claude
    const claudeTools = tools.map(tool => ({
        name: tool.name,
        description: tool.description,
        input_schema: tool.inputSchema
    }));

    // Start conversation with Claude
    const message = await anthropic.messages.create({
        model: 'claude-3-5-sonnet-20241022',
        max_tokens: 1024,
        tools: claudeTools,
        messages: [{
            role: 'user',
            content: userMessage
        }]
    });

    // Handle tool use
    for (const content of message.content) {
        if (content.type === 'tool_use') {
            const toolName = content.name;
            const toolInput = content.input;
            
            // Call MCP server
            const result = await mcpClient.callTool(toolName, toolInput);
            
            // Continue conversation with result
            const response = await anthropic.messages.create({
                model: 'claude-3-5-sonnet-20241022',
                max_tokens: 1024,
                tools: claudeTools,
                messages: [
                    {
                        role: 'user',
                        content: userMessage
                    },
                    {
                        role: 'assistant',
                        content: message.content
                    },
                    {
                        role: 'user',
                        content: [{
                            type: 'tool_result',
                            tool_use_id: content.id,
                            content: JSON.stringify(result.result || result)
                        }]
                    }
                ]
            });
            
            return response;
        }
    }
    
    return message;
}
```

## Option 2: React Frontend Example

### Complete React Component

```jsx
// App.jsx
import React, { useState } from 'react';
import Anthropic from '@anthropic-ai/sdk';
import { MCPClient } from './mcp-client';

const anthropic = new Anthropic({
    apiKey: process.env.REACT_APP_ANTHROPIC_API_KEY
});

const mcpClient = new MCPClient('http://localhost:8000');

function App() {
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState('');
    const [loading, setLoading] = useState(false);

    const handleSend = async () => {
        if (!input.trim()) return;

        const userMessage = input;
        setInput('');
        setLoading(true);

        // Add user message
        setMessages(prev => [...prev, { role: 'user', content: userMessage }]);

        try {
            // Get tools from MCP server
            const tools = await mcpClient.listTools();
            
            const claudeTools = tools.map(tool => ({
                name: tool.name,
                description: tool.description,
                input_schema: tool.inputSchema
            }));

            // Call Claude
            const response = await anthropic.messages.create({
                model: 'claude-3-5-sonnet-20241022',
                max_tokens: 1024,
                tools: claudeTools,
                messages: [
                    ...messages.map(m => ({ role: m.role, content: m.content })),
                    { role: 'user', content: userMessage }
                ]
            });

            // Handle tool use
            let finalResponse = response;
            for (const content of response.content) {
                if (content.type === 'tool_use') {
                    // Execute tool via MCP server
                    const toolResult = await mcpClient.callTool(
                        content.name,
                        content.input
                    );

                    // Continue conversation
                    finalResponse = await anthropic.messages.create({
                        model: 'claude-3-5-sonnet-20241022',
                        max_tokens: 1024,
                        tools: claudeTools,
                        messages: [
                            ...messages.map(m => ({ role: m.role, content: m.content })),
                            { role: 'user', content: userMessage },
                            { role: 'assistant', content: response.content },
                            {
                                role: 'user',
                                content: [{
                                    type: 'tool_result',
                                    tool_use_id: content.id,
                                    content: JSON.stringify(toolResult.result || toolResult)
                                }]
                            }
                        ]
                    });
                }
            }

            // Add assistant response
            setMessages(prev => [...prev, {
                role: 'assistant',
                content: finalResponse.content[0].text
            }]);

        } catch (error) {
            console.error('Error:', error);
            setMessages(prev => [...prev, {
                role: 'assistant',
                content: `Error: ${error.message}`
            }]);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="app">
            <div className="messages">
                {messages.map((msg, idx) => (
                    <div key={idx} className={`message ${msg.role}`}>
                        <strong>{msg.role}:</strong> {msg.content}
                    </div>
                ))}
            </div>
            <div className="input-area">
                <input
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && handleSend()}
                    placeholder="Ask Claude to scrape a page..."
                    disabled={loading}
                />
                <button onClick={handleSend} disabled={loading}>
                    {loading ? 'Sending...' : 'Send'}
                </button>
            </div>
        </div>
    );
}

export default App;
```

## Option 3: Simple HTML/JavaScript Example

```html
<!DOCTYPE html>
<html>
<head>
    <title>Claude + MCP Server</title>
    <script src="https://cdn.jsdelivr.net/npm/@anthropic-ai/sdk@0.20.0/index.js"></script>
</head>
<body>
    <h1>Claude with Web Scraping</h1>
    <div id="chat"></div>
    <input type="text" id="userInput" placeholder="Ask Claude...">
    <button onclick="sendMessage()">Send</button>

    <script>
        const MCP_BASE_URL = 'http://localhost:8000';
        const ANTHROPIC_API_KEY = 'your-api-key-here'; // Replace with your key

        async function listTools() {
            const response = await fetch(`${MCP_BASE_URL}/tools`);
            return await response.json();
        }

        async function callTool(toolName, arguments_) {
            const response = await fetch(`${MCP_BASE_URL}/tools/call`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ name: toolName, arguments: arguments_ })
            });
            return await response.json();
        }

        async function sendMessage() {
            const input = document.getElementById('userInput');
            const message = input.value;
            input.value = '';

            addMessage('user', message);

            try {
                // Get tools
                const tools = await listTools();
                const claudeTools = tools.map(t => ({
                    name: t.name,
                    description: t.description,
                    input_schema: t.inputSchema
                }));

                // Call Claude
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
                        const toolResult = await callTool(content.name, content.input);
                        
                        // Continue conversation with result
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
            div.innerHTML = `<strong>${role}:</strong> ${content}`;
            chat.appendChild(div);
        }
    </script>
</body>
</html>
```

## Option 4: Using MCP Protocol Directly

If you want to use the full MCP protocol endpoint:

```javascript
async function mcpCall(method, params) {
    const response = await fetch('http://localhost:8000/mcp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ method, params })
    });
    return await response.json();
}

// List tools
const tools = await mcpCall('tools/list', {});

// Call tool
const result = await mcpCall('tools/call', {
    name: 'scrape_page',
    arguments: { url: 'https://example.com' }
});
```

## CORS Configuration

If you're running the frontend on a different port (e.g., `localhost:3000`), you need to enable CORS in the MCP server.

Add this to `src/mcp_server.py`:

```python
from fastapi.middleware.cors import CORSMiddleware

# In MCPServer.__init__ or _register_routes:
self.app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # Add your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Quick Test

Test the connection from your browser console:

```javascript
// Test MCP server
fetch('http://localhost:8000/health')
    .then(r => r.json())
    .then(console.log);

// List tools
fetch('http://localhost:8000/tools')
    .then(r => r.json())
    .then(console.log);

// Test scraping
fetch('http://localhost:8000/tools/call', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
        name: 'scrape_page',
        arguments: { url: 'https://example.com' }
    })
})
.then(r => r.json())
.then(console.log);
```

## Example Prompts for Claude

Once integrated, you can ask Claude:

- "Scrape example.com and tell me what's on the page"
- "Extract all links from example.com"
- "Get the headings from example.com"
- "What's the pricing on example.com?"

Claude will automatically use the MCP tools to answer!

## Next Steps

1. **Get Anthropic API Key**: https://console.anthropic.com
2. **Add CORS** if frontend is on different port
3. **Test connection** using browser console
4. **Build your frontend** using one of the examples above

Your MCP server is ready to use with Claude! 🚀


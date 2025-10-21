# Analytics Agent v2 - Technical Specifications

**Version**: 2.0.0  
**Last Updated**: October 2025  
**Related**: PRD.md

---

## Table of Contents

1. [Technology Stack](#technology-stack)
2. [OpenAI Agents SDK Integration](#openai-agents-sdk-integration)
3. [MCP Service Implementation](#mcp-service-implementation)
4. [Agent Implementation](#agent-implementation)
5. [FastAPI Backend](#fastapi-backend)
6. [Frontend Implementation](#frontend-implementation)
7. [Context Management](#context-management)
8. [Session Management](#session-management)
9. [Streaming Architecture](#streaming-architecture)
10. [Error Handling](#error-handling)
11. [Testing Strategy](#testing-strategy)
12. [Deployment](#deployment)

---

## Technology Stack

### Backend Dependencies

```toml
# pyproject.toml
[project]
name = "analytics-agent-v2"
version = "2.0.0"
description = "Analytics Agent using OpenAI Agents SDK"
requires-python = ">=3.10"
dependencies = [
    "openai>=1.54.0",         # OpenAI Agents SDK
    "fastapi>=0.115.0",       # Web framework
    "uvicorn[standard]>=0.32.0",  # ASGI server
    "pydantic>=2.10.0",       # Data validation
    "pydantic-settings>=2.6.0",  # Settings management
    "python-dotenv>=1.0.1",   # Environment variables
    "httpx>=0.27.2",          # Async HTTP client (for HTTP MCP)
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3.3",
    "pytest-asyncio>=0.24.0",
    "ruff>=0.7.3",
    "mypy>=1.13.0",
]

[tool.uv]
dev-dependencies = [
    "pytest>=8.3.3",
    "pytest-asyncio>=0.24.0",
]
```

### Frontend Dependencies

```json
{
  "name": "analytics-agent-v2-frontend",
  "version": "2.0.0",
  "dependencies": {
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "next": "^15.0.0",
    "typescript": "^5.6.0",
    "react-markdown": "^9.0.0",
    "remark-gfm": "^4.0.0",
    "rehype-highlight": "^7.0.0"
  },
  "devDependencies": {
    "@types/react": "^19.0.0",
    "@types/node": "^22.0.0",
    "tailwindcss": "^3.4.0",
    "autoprefixer": "^10.4.0",
    "postcss": "^8.4.0"
  }
}
```

---

## OpenAI Agents SDK Integration

### Core Concepts

The OpenAI Agents SDK provides several key primitives:

1. **Agent**: Defines the AI agent with instructions and tools
2. **Session**: Manages conversation history automatically
3. **Runner**: Orchestrates agent execution
4. **Tools**: Functions the agent can call
5. **Guardrails**: Input/output validation (future)
6. **Handoffs**: Transfer to specialized agents (future)

### Agent SDK Architecture

```python
from agents import Agent, Session, Runner

# 1. Define tools
async def my_tool(param: str) -> str:
    """Tool description"""
    result = await do_something(param)
    return result

# 2. Create agent
agent = Agent(
    name="Analytics Agent",
    instructions="System prompt here",
    tools=[my_tool],
)

# 3. Create session for conversation history
session = Session()

# 4. Run agent
result = await Runner.run(
    agent=agent,
    input_data={"message": "User question"},
    session=session,
)
```

### Our Implementation Strategy

**Integration Points**:
- **Tools**: Convert MCP tools → Agent tools dynamically
- **Instructions**: Combine agent prompts + MCP prompts + session ID
- **Session**: Use for conversation history, enhance with our session ID format
- **Runner**: Use for execution, wrap with our streaming logic

---

## MCP Integration - SDK Native Support

**IMPORTANT**: The OpenAI Agents SDK has **built-in MCP support**. We do NOT need a custom MCP service layer.

### How It Works

```python
from agents import Agent
from agents.mcp import MCPServerStdio, MCPServerSse

# 1. Initialize MCP servers
cube_server = MCPServerStdio(
    name="cube",
    command="uv",
    args=["run", "cube-mcp-server"],
    env={"CUBE_API_URL": "...", "CUBE_API_SECRET": "..."},
)

# 2. Create agent with MCP servers
# SDK automatically discovers tools!
agent = Agent(
    name="Analytics Agent",
    instructions="You are a data analytics assistant...",
    mcp_servers=[cube_server],  # Magic happens here
)

# 3. Run agent
# SDK handles tool discovery, execution, everything!
result = await Runner.run(agent, input_data, session)
```

### What the SDK Does Automatically

1. **Tool Discovery**: Calls `tools/list` on each MCP server
2. **Tool Registration**: Converts MCP tools → OpenAI function schemas
3. **Tool Execution**: Calls `tools/call` when LLM invokes a tool
4. **Prompt Fetching**: Calls `prompts/list` and `prompts/get` if needed
5. **Connection Management**: Handles stdio/SSE transports, retries, errors

### Agent Has Zero Tool Knowledge

```python
# ❌ BAD - Agent knows about specific tools
agent = Agent(
    instructions="Use describe_data to get schema, then read_data to query...",
    tools=[describe_data, read_data],  # Hardcoded tools
)

# ✅ GOOD - Agent is generic
agent = Agent(
    instructions="You are a data analytics assistant. Use available tools to help users analyze data.",
    mcp_servers=[cube_server, datahub_server],  # SDK discovers tools
)
```

The agent receives:
- Generic instructions about being an analytics assistant
- Access to "tools" (it doesn't know they're from MCP)
- Domain-specific guidance from MCP server prompts

The agent does NOT receive:
- List of tool names
- Tool descriptions
- Knowledge that MCP exists

### Benefits

1. **Truly Generic**: Agent works with any MCP server
2. **Less Code**: ~300 lines of custom MCP code eliminated
3. **Better Reliability**: SDK handles edge cases (retries, timeouts, etc.)
4. **Easier Testing**: Mock MCP servers at SDK level
5. **Future-Proof**: SDK updates benefit us automatically

---

## Agent Implementation

### Agent Factory

```python
# agent.py
from agents import Agent
from agents.mcp import MCPServerStdio, MCPServerSse
from typing import List
import json
from pathlib import Path

class AnalyticsAgentFactory:
    """
    Factory for creating analytics agents.
    
    CRITICAL: The agent has ZERO knowledge of what tools MCP servers provide.
    The OpenAI Agents SDK automatically discovers tools from MCP servers.
    The agent only knows it's an analytics assistant with access to data.
    """
    
    def __init__(self, mcp_config_path: str = "config/mcp_config.json"):
        self.mcp_config = self._load_mcp_config(mcp_config_path)
        
    def _load_mcp_config(self, path: str) -> dict:
        """Load MCP server configuration"""
        with open(path) as f:
            return json.load(f)
    
    def _load_base_instructions(self) -> str:
        """
        Load agent's base system prompts.
        
        IMPORTANT: These prompts should be GENERIC analytics instructions.
        NO mention of specific MCP servers, tools, or data sources.
        """
        with open("prompts/agent_prompts.md") as f:
            return f.read()
    
    async def _initialize_mcp_servers(self) -> List:
        """
        Initialize MCP servers from configuration.
        
        The SDK will automatically discover tools from these servers.
        The agent doesn't need to know what tools exist.
        """
        servers = []
        
        for server_name, config in self.mcp_config["servers"].items():
            if config["type"] == "stdio":
                server = MCPServerStdio(
                    name=server_name,
                    command=config["command"],
                    args=config["args"],
                    env=config.get("env", {}),
                    cache_tools_list=True,  # Cache for performance
                )
            elif config["type"] == "sse":
                server = MCPServerSse(
                    name=server_name,
                    url=config["url"],
                    headers=config.get("headers", {}),
                    cache_tools_list=True,
                )
            else:
                raise ValueError(f"Unsupported MCP transport: {config['type']}")
            
            servers.append(server)
        
        return servers
    
    async def _load_mcp_prompts(self, servers: List) -> str:
        """
        Load prompts from MCP servers.
        
        MCP servers can provide domain-specific prompts that guide the agent
        on how to work with their data. The agent receives these as generic
        instructions without knowing they come from MCP.
        """
        all_instructions = []
        
        for server in servers:
            try:
                # List available prompts from this server
                prompts = await server.list_prompts()
                
                # Fetch each prompt's content
                for prompt in prompts:
                    prompt_result = await server.get_prompt(
                        prompt.name,
                        arguments={}  # No arguments needed for static prompts
                    )
                    
                    # Extract instruction text from prompt messages
                    for message in prompt_result.messages:
                        if hasattr(message.content, 'text'):
                            all_instructions.append(message.content.text)
                        elif isinstance(message.content, str):
                            all_instructions.append(message.content)
                            
            except Exception as e:
                # Server doesn't support prompts or prompt fetch failed
                # This is OK - not all MCP servers provide prompts
                pass
        
        return "\n\n".join(all_instructions)
    
    async def create_agent(self, session_id: str) -> Agent:
        """
        Create agent with generic analytics instructions.
        
        The agent knows:
        - It's an analytics assistant
        - It has access to data tools (discovered automatically by SDK)
        - How to analyze and present data
        - The current session ID
        
        The agent does NOT know:
        - That it's using MCP (implementation detail)
        - What specific tools are available (SDK discovers them)
        - What data sources exist (MCP servers provide access)
        - Any Cube.js, DataHub, or data-source-specific concepts
        """
        
        # 1. Load generic analytics instructions
        base_instructions = self._load_base_instructions()
        
        # 2. Initialize MCP servers (SDK will auto-discover tools)
        mcp_servers = await self._initialize_mcp_servers()
        
        # 3. Load domain-specific instructions from MCP servers (if any)
        mcp_instructions = await self._load_mcp_prompts(mcp_servers)
        
        # 4. Combine instructions
        full_instructions = f"""
{base_instructions}

{mcp_instructions}

Current session ID: {session_id}
Use this session ID when logging interactions.
"""
        
        # 5. Create agent - SDK automatically discovers tools from mcp_servers
        agent = Agent(
            name="Analytics Agent",
            instructions=full_instructions,
            mcp_servers=mcp_servers,  # SDK handles tool discovery!
        )
        
        return agent
```

**Key Changes from Previous Version**:

1. **Native MCP Support**: Use SDK's `mcp_servers` parameter instead of manual tool conversion
2. **No Tool Awareness**: Agent doesn't see or manipulate tool list - SDK handles it
3. **No MCP Service Layer Needed**: SDK has built-in MCP clients (`MCPServerStdio`, `MCPServerSse`)
4. **Cleaner Code**: ~70% less code, much simpler
5. **Tool Caching**: SDK automatically caches tool lists for performance

---

## FastAPI Backend

### Main Server

```python
# main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Optional
import json
import uuid
import asyncio
from datetime import datetime
from pathlib import Path

from agents import Session, Runner
from agent import AnalyticsAgentFactory

# Initialize FastAPI
app = FastAPI(title="Analytics Agent v2")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3002"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global services
agent_factory: Optional[AnalyticsAgentFactory] = None
sessions: Dict[str, Session] = {}  # Store sessions by ID


@app.on_event("startup")
async def startup():
    """Initialize services on startup"""
    global agent_factory
    
    # Initialize agent factory (loads MCP config)
    agent_factory = AnalyticsAgentFactory("config/mcp_config.json")


@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    # SDK handles MCP server cleanup automatically
    pass


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class ChatMessage(BaseModel):
    role: str
    content: str


@app.get("/health")
async def health():
    """Health check"""
    return {"status": "ok"}


@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    """Stream chat responses with tool execution"""
    
    async def event_generator():
        try:
            # Step 1: Get or create session
            session_id = request.session_id
            if not session_id or session_id not in sessions:
                # New conversation
                session_id = f"session_{datetime.now().strftime('%Y%m%d')}_{uuid.uuid4().hex[:8]}"
                sessions[session_id] = Session()
                
                yield f"event: session_start\n"
                yield f"data: {json.dumps({'session_id': session_id})}\n\n"
            
            session = sessions[session_id]
            
            # Step 2: Create agent (dynamic tools + prompts)
            agent = await agent_factory.create_agent(session_id)
            
            yield f"event: agent_ready\n"
            yield f"data: {json.dumps({'tools': len(agent.tools)})}\n\n"
            
            # Step 3: Run agent with streaming
            result = await Runner.run(
                agent=agent,
                input_data={"message": request.message},
                session=session,
                stream=True,  # Enable streaming if SDK supports
            )
            
            # Step 4: Stream results
            # Note: Actual streaming depends on SDK implementation
            # May need to poll session for updates
            
            yield f"event: final\n"
            yield f"data: {json.dumps({
                'response': result.get('response', ''),
                'session_id': session_id,
            })}\n\n"
            
        except Exception as e:
            yield f"event: error\n"
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
    )


@app.delete("/api/session/{session_id}")
async def delete_session(session_id: str):
    """Delete session (clear history)"""
    if session_id in sessions:
        del sessions[session_id]
        return {"status": "deleted"}
    raise HTTPException(status_code=404, detail="Session not found")
```

---

## Frontend Implementation

### Main Chat Page

```typescript
// app/page.tsx
'use client';

import { useState, useEffect } from 'react';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  streaming?: boolean;
  data?: {
    tool_trace?: any[];
  };
}

export default function ChatPage() {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage: Message = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    // Add placeholder for assistant message
    const assistantIndex = messages.length + 1;
    setMessages(prev => [...prev, {
      role: 'assistant',
      content: '',
      streaming: true,
    }]);

    try {
      const response = await fetch('http://localhost:8000/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: input,
          session_id: sessionId,
        }),
      });

      if (!response.body) {
        throw new Error('No response body');
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let assistantContent = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const eventStrings = chunk.split('\n\n').filter(s => s.trim() !== '');

        for (const eventString of eventStrings) {
          const lines = eventString.split('\n');
          const eventType = lines[0].replace('event: ', '');
          const eventData = lines[1].replace('data: ', '');

          if (eventType === 'session_start') {
            const data = JSON.parse(eventData);
            setSessionId(data.session_id);
          } else if (eventType === 'chunk') {
            assistantContent += eventData;
            setMessages(prev => {
              const updated = [...prev];
              updated[assistantIndex] = {
                ...updated[assistantIndex],
                content: assistantContent,
              };
              return updated;
            });
          } else if (eventType === 'final') {
            const data = JSON.parse(eventData);
            setMessages(prev => {
              const updated = [...prev];
              updated[assistantIndex] = {
                role: 'assistant',
                content: data.response,
                streaming: false,
              };
              return updated;
            });
          }
        }
      }
    } catch (error) {
      console.error('Error:', error);
      setMessages(prev => {
        const updated = [...prev];
        updated[assistantIndex] = {
          role: 'assistant',
          content: `Error: ${error}`,
          streaming: false,
        };
        return updated;
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b px-6 py-4">
        <h1 className="text-2xl font-bold">Analytics Agent v2</h1>
        <p className="text-sm text-gray-500">OpenAI Agents SDK + MCP</p>
      </header>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4">
        {messages.map((message, i) => (
          <div key={i} className={message.role === 'user' ? 'flex justify-end' : ''}>
            {message.role === 'user' ? (
              <div className="bg-blue-600 text-white px-4 py-3 rounded-lg max-w-2xl">
                {message.content}
              </div>
            ) : (
              <div className="bg-white border rounded-lg p-4 max-w-4xl">
                {message.content}
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Input */}
      <footer className="bg-white border-t px-6 py-4">
        <form onSubmit={handleSubmit} className="flex space-x-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={loading ? "Thinking..." : "Ask a question..."}
            className="flex-1 border rounded-lg px-4 py-2"
            disabled={loading}
          />
          <button
            type="submit"
            className="bg-blue-600 text-white px-5 py-2 rounded-lg"
            disabled={loading}
          >
            Send
          </button>
        </form>
      </footer>
    </div>
  );
}
```

---

## Context Management

### Schema Summarization

```python
# utils/schema_summarizer.py
def summarize_schema(full_schema: dict) -> str:
    """
    Create concise summary of schema.
    Reduces ~85K tokens → ~10K tokens.
    
    NOTE: This should eventually move to MCP server
    as describe_data(format="summary") parameter.
    """
    try:
        cubes = full_schema.get("cubes", [])
        
        parts = ["# Data Schema Summary\n"]
        parts.append(f"**Total Cubes**: {len(cubes)}\n")
        
        for cube in cubes[:50]:
            cube_name = cube.get("name", "")
            cube_type = cube.get("type", "cube")
            title = cube.get("title", "")
            description = cube.get("description", "")
            
            parts.append(f"\n## {cube_name}")
            if title and title != cube_name:
                parts.append(f" - {title}")
            parts.append(f" ({cube_type})")
            
            if description:
                short_desc = description[:200] + "..." if len(description) > 200 else description
                parts.append(f"\n{short_desc}")
            
            # Measures with types (CRITICAL!)
            measures = cube.get("measures", [])
            if measures:
                parts.append(f"\n**Measures** ({len(measures)}): ")
                key_measures = [
                    f"{m.get('name', '')} ({m.get('type', 'unknown')})" 
                    for m in measures[:5]
                ]
                parts.append(", ".join(key_measures))
                if len(measures) > 5:
                    parts.append(f" ... +{len(measures)-5} more")
            
            # Dimensions with types (CRITICAL!)
            dimensions = cube.get("dimensions", [])
            if dimensions:
                parts.append(f"\n**Dimensions** ({len(dimensions)}): ")
                key_dims = [
                    f"{d.get('name', '')} ({d.get('type', 'unknown')})" 
                    for d in dimensions[:5]
                ]
                parts.append(", ".join(key_dims))
                if len(dimensions) > 5:
                    parts.append(f" ... +{len(dimensions)-5} more")
            
            parts.append("\n")
        
        if len(cubes) > 50:
            parts.append(f"\n... and {len(cubes) - 50} more cubes\n")
        
        parts.append("\n---\n")
        parts.append("**IMPORTANT - Field Types**:\n")
        parts.append("- `(time)` fields: Use in timeDimensions with granularity\n")
        parts.append("- `(string)` fields: Use as dimensions/filters (NOT timestamps!)\n")
        parts.append("- `(number)` fields: Use as measures or for grouping\n")
        
        return "".join(parts)
    
    except Exception as e:
        return "# Schema Summary\n\n*Schema details available from describe_data tool*"
```

### Session Context Manager

```python
# utils/context_manager.py
from agents import Session

class ContextManager:
    """Manage conversation context within token limits"""
    
    def __init__(self, max_tokens: int = 128000):
        self.max_tokens = max_tokens
        self.schema_cache: Dict[str, str] = {}
    
    async def prepare_session_for_continuation(
        self, 
        session: Session,
        session_id: str,
    ) -> Session:
        """
        Prepare session for continuation by managing context.
        
        OpenAI Agents SDK handles most of this automatically,
        but we may need to:
        1. Replace full schema with summary
        2. Ensure we don't exceed token limits
        """
        
        # Note: SDK Session object manages history internally
        # This method is a placeholder for future optimizations
        
        # If we need to manually trim:
        # messages = session.get_messages()  # hypothetical
        # trimmed = self._trim_messages(messages)
        # session.set_messages(trimmed)  # hypothetical
        
        return session
    
    def _trim_messages(self, messages: List[Dict]) -> List[Dict]:
        """Trim messages to fit in context window"""
        # Keep system messages
        # Keep last 2 user exchanges
        # Deduplicate
        # etc.
        pass
```

---

## Session Management

### Session ID Strategy

```python
# utils/session.py
import uuid
from datetime import datetime
from typing import Optional

def generate_session_id() -> str:
    """Generate unique session ID"""
    date_str = datetime.now().strftime("%Y%m%d")
    random_hex = uuid.uuid4().hex[:8]
    return f"session_{date_str}_{random_hex}"

def extract_session_id_from_messages(messages: List[Dict]) -> Optional[str]:
    """Extract session ID from conversation history"""
    import re
    
    for msg in messages:
        if msg.get("role") == "system":
            content = msg.get("content", "")
            match = re.search(r'session_\d{8}_[a-f0-9]{8}', content)
            if match:
                return match.group(0)
    
    return None
```

---

## Streaming Architecture

### Event Types

```python
# models/events.py
from enum import Enum
from pydantic import BaseModel
from typing import Any, Dict, Optional

class EventType(str, Enum):
    SESSION_START = "session_start"
    AGENT_READY = "agent_ready"
    TOOL_DISCOVERY = "tool_discovery"
    TOOL_CALL = "tool_call"
    TOOL_RESPONSE = "tool_response"
    CHUNK = "chunk"
    FINAL = "final"
    ERROR = "error"

class StreamEvent(BaseModel):
    event: EventType
    data: Dict[str, Any]

    def to_sse(self) -> str:
        """Convert to Server-Sent Event format"""
        import json
        return f"event: {self.event}\ndata: {json.dumps(self.data)}\n\n"
```

---

## Error Handling

### Error Recovery Strategy

```python
# utils/error_handler.py
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class AgentError(Exception):
    """Base exception for agent errors"""
    pass

class MCPConnectionError(AgentError):
    """MCP server connection failed"""
    pass

class ToolExecutionError(AgentError):
    """Tool execution failed"""
    pass

class ContextLimitError(AgentError):
    """Context window limit exceeded"""
    pass

async def handle_agent_error(
    error: Exception, 
    context: Dict,
) -> Optional[str]:
    """
    Handle agent errors gracefully.
    
    Returns user-friendly error message or None if should retry.
    """
    
    if isinstance(error, MCPConnectionError):
        logger.error(f"MCP connection failed: {error}")
        return "Unable to connect to data source. Please try again later."
    
    elif isinstance(error, ToolExecutionError):
        logger.warning(f"Tool execution failed: {error}")
        # Let agent see error and potentially retry
        return None
    
    elif isinstance(error, ContextLimitError):
        logger.warning(f"Context limit exceeded: {error}")
        return "Conversation is too long. Please start a new conversation."
    
    else:
        logger.error(f"Unexpected error: {error}", exc_info=True)
        return "An unexpected error occurred. Please try again."
```

---

## Testing Strategy

### Unit Tests

```python
# tests/test_mcp_service.py
import pytest
from services.mcp_service import MCPService

@pytest.mark.asyncio
async def test_list_tools():
    """Test tool discovery"""
    service = MCPService("config/test_mcp_config.json")
    await service.initialize()
    
    tools = await service.list_tools()
    
    assert len(tools) > 0
    assert all("name" in tool for tool in tools)
    assert all("_mcp_server" in tool for tool in tools)
    
    await service.shutdown()

@pytest.mark.asyncio
async def test_call_tool():
    """Test tool execution"""
    service = MCPService("config/test_mcp_config.json")
    await service.initialize()
    
    result = await service.call_tool(
        "describe_data", 
        {},
        server_name="test-server"
    )
    
    assert "cubes" in result or "tables" in result
    
    await service.shutdown()
```

### Integration Tests

```python
# tests/test_e2e.py
import pytest
from main import app
from fastapi.testclient import TestClient

client = TestClient(app)

def test_chat_endpoint():
    """Test end-to-end chat flow"""
    response = client.post(
        "/api/chat/stream",
        json={"message": "What data is available?"}
    )
    
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/event-stream"
    
    # Parse SSE events
    events = parse_sse(response.content)
    
    assert any(e["event"] == "session_start" for e in events)
    assert any(e["event"] == "final" for e in events)

def parse_sse(content: bytes) -> list:
    """Parse SSE response into events"""
    events = []
    for chunk in content.decode().split("\n\n"):
        if not chunk:
            continue
        lines = chunk.split("\n")
        event = {}
        for line in lines:
            if line.startswith("event:"):
                event["event"] = line[6:].strip()
            elif line.startswith("data:"):
                import json
                event["data"] = json.loads(line[5:].strip())
        if event:
            events.append(event)
    return events
```

---

## Deployment

### Docker

```dockerfile
# Dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install uv
RUN pip install uv

# Copy dependencies
COPY pyproject.toml ./
RUN uv sync

# Copy application
COPY . .

# Expose port
EXPOSE 8000

# Run application
CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Docker Compose

```yaml
# docker-compose.yml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - CUBE_API_URL=${CUBE_API_URL}
      - CUBE_API_SECRET=${CUBE_API_SECRET}
    volumes:
      - ./backend/chat_logs.jsonl:/app/chat_logs.jsonl
  
  frontend:
    build: ./frontend
    ports:
      - "3002:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000
    depends_on:
      - backend
```

### Kubernetes

```yaml
# helm/values.yaml
replicaCount: 2

image:
  repository: analytics-agent-v2
  tag: latest
  pullPolicy: IfNotPresent

service:
  type: ClusterIP
  port: 8000

ingress:
  enabled: true
  className: nginx
  hosts:
    - host: analytics-agent.example.com
      paths:
        - path: /
          pathType: Prefix

env:
  - name: OPENAI_API_KEY
    valueFrom:
      secretKeyRef:
        name: openai-credentials
        key: api-key
```

---

## Appendix: Key Differences from v1

| Aspect | v1 (FastAPI + Function Calling) | v2 (Agents SDK) |
|--------|----------------------------------|------------------|
| **Orchestration** | Manual while loop | `Runner.run()` |
| **History** | Manual list tracking | SDK `Session` |
| **Tools** | Manual execution | SDK tool framework |
| **Streaming** | Custom SSE | SDK streaming + SSE |
| **Error Recovery** | Manual try/catch | SDK + guardrails |
| **Tracing** | Custom logging | SDK built-in |
| **Context Mgmt** | Custom trimming | SDK + custom summarization |

---

## Implementation Checklist

### Week 1: Core Infrastructure
- [ ] Set up project structure
- [ ] Implement MCPService (stdio + HTTP transports)
- [ ] Test MCP connection to Cube server
- [ ] Implement AnalyticsAgentFactory
- [ ] Create basic Agent with one tool
- [ ] Test agent execution locally

### Week 2: Backend API
- [ ] Implement FastAPI endpoints
- [ ] Add SSE streaming
- [ ] Implement session management
- [ ] Add error handling
- [ ] Test multi-turn conversations
- [ ] Add audit logging

### Week 3: Frontend
- [ ] Set up Next.js project
- [ ] Implement chat interface
- [ ] Connect to streaming backend
- [ ] Add markdown rendering
- [ ] Add tool trace visualization
- [ ] Add token usage indicator

### Week 4: Testing & Polish
- [ ] Write unit tests
- [ ] Write integration tests
- [ ] End-to-end testing
- [ ] Performance optimization
- [ ] Documentation
- [ ] Docker setup
- [ ] Deployment guide

---

**Ready to Start?** Begin with Week 1, setting up the core infrastructure and MCP service layer.


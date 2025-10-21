# Analytics Agent v2 - OpenAI Implementation

A self-service analytics AI agent built with **OpenAI Assistants API** and the **Model Context Protocol (MCP)**.

## 🎯 Key Features

### OpenAI Native Capabilities
- ✅ **OpenAI Assistants API** - Native threading and message management
- ✅ **Function Calling** - Automatic tool execution orchestration
- ✅ **Streaming Support** - Real-time updates via Server-Sent Events
- ✅ **Session Management** - Built-in conversation history

### MCP Integration
- ✅ **Generic Architecture** - Works with ANY MCP server without code changes
- ✅ **Dynamic Tool Discovery** - Discovers and registers tools at runtime
- ✅ **Multiple Transports** - Supports stdio (local) and HTTP (remote) MCP servers
- ✅ **Domain Prompts** - Loads data-source specific guidance from MCP servers

### User Experience
- ✅ **Real-time Streaming** - See tool calls and responses as they happen
- ✅ **Tool Trace Visualization** - Inspect tool parameters and results
- ✅ **Markdown Rendering** - Beautiful formatting with code highlighting
- ✅ **Session Persistence** - Continue conversations across refreshes

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- OpenAI API key
- Running MCP server (e.g., Cube MCP server)

### 1. Backend Setup

```bash
cd backend

# Create .env file
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Install dependencies
pip install uv  # or use pip
uv sync

# Configure MCP servers
# Edit config/mcp_config.json with your MCP server details

# Start backend
uv run python main.py
# Runs on http://localhost:8000
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Create environment file
cp .env.local.example .env.local
# Edit if your backend runs on a different port

# Start frontend
npm run dev
# Runs on http://localhost:3000
```

### 3. Open Browser

Visit http://localhost:3000 and start asking questions!

**Try these:**
- "What data is available?"
- "Show me revenue for last quarter"
- "What are the top 10 customers by revenue?"

## 📁 Project Structure

```
analytics-agent/
├── backend/
│   ├── main.py                    # FastAPI server with SSE streaming
│   ├── services/
│   │   ├── mcp_service.py         # Generic MCP client (stdio + HTTP)
│   │   └── agent_service.py       # OpenAI Assistants API wrapper
│   ├── utils/
│   │   ├── session_manager.py     # Session IDs and audit logging
│   │   └── schema_summarizer.py   # Token optimization utilities
│   ├── config/
│   │   ├── mcp_config.json        # MCP server configuration
│   │   └── llm_config.json        # LLM settings
│   ├── prompts/
│   │   └── agent_prompts.md       # Generic analytics instructions
│   ├── pyproject.toml             # Python dependencies
│   ├── .env                       # Environment variables
│   └── chat_logs.jsonl            # Audit log (auto-created)
├── frontend/
│   ├── app/
│   │   ├── page.tsx               # Main chat interface
│   │   ├── layout.tsx             # App layout
│   │   └── globals.css            # Styles
│   ├── package.json               # Node dependencies
│   └── tsconfig.json              # TypeScript config
├── PRD.md                         # Product requirements
├── TECHNICAL_SPECS.md             # Technical specifications
└── README_V2.md                   # This file
```

## 🔧 Configuration

### Backend Environment (`.env`)

```bash
# OpenAI
OPENAI_API_KEY=sk-...

# Server
HOST=0.0.0.0
PORT=8000
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3002

# Logging
LOG_LEVEL=INFO
CHAT_LOG_PATH=./chat_logs.jsonl
```

### MCP Configuration (`config/mcp_config.json`)

```json
{
  "servers": {
    "cube-local": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "--project", "/path/to/cube-mcp-server", "cube-mcp-server"],
      "env": {
        "CUBE_API_URL": "http://localhost:4000",
        "CUBE_API_SECRET": "${CUBE_API_SECRET}"
      }
    }
  }
}
```

**To add more MCP servers**, just add entries to the `servers` object. The agent will automatically discover and use all tools from all configured servers.

### LLM Configuration (`config/llm_config.json`)

```json
{
  "provider": "openai",
  "model": "gpt-4o",
  "temperature": 0.1,
  "max_tokens": 4096
}
```

## 🏗️ Architecture

### How It Works

```
User Question
    ↓
[Frontend] Next.js UI
    ↓ (SSE streaming)
[Backend] FastAPI Server
    ↓
[Agent Service] OpenAI Assistants API
    ├── Generic instructions
    ├── MCP server prompts
    └── Discovered tools
    ↓
[MCP Service] Generic MCP Client
    ├── stdio transport (local servers)
    └── HTTP transport (remote servers)
    ↓
[MCP Servers] Cube, DataHub, Snowflake, etc.
    ↓
[Data Sources] Your databases
```

### Key Principles

#### 1. MCP-Agnostic Design

The agent has **ZERO hardcoded knowledge** of:
- What MCP servers are configured
- What tools are available
- Any data source concepts (Cube.js, DataHub, etc.)

The agent only knows:
- It's an analytics assistant
- It has access to dynamically discovered tools
- How to analyze and present data

#### 2. OpenAI-First Approach

Leverage OpenAI's native capabilities:
- **Assistants API** for agent orchestration (not manual loops)
- **Threads** for conversation management (not manual history)
- **Function Calling** for tool execution (not custom logic)
- **Streaming** for real-time updates

#### 3. Clean Separation of Concerns

- **Frontend**: UI, streaming, visualization
- **Backend**: HTTP, SSE, session management
- **Agent Service**: OpenAI API wrapper, tool discovery
- **MCP Service**: Generic protocol client
- **MCP Servers**: Data source specific logic

## 📊 API Endpoints

### Health Check
```http
GET /health
```

### List Available Tools
```http
GET /api/tools
```

### Chat (Streaming)
```http
POST /api/chat/stream
Content-Type: application/json

{
  "message": "What is revenue?",
  "session_id": "session_20251014_a3f8c2d1"  // optional
}
```

**Response**: Server-Sent Events stream

```
event: session_start
data: {"session_id": "session_20251014_a3f8c2d1"}

event: agent_ready
data: {"tools_count": 5}

event: tool_call
data: {"tool": "describe_data", "arguments": {}}

event: tool_response
data: {"tool": "describe_data", "success": true, "result": {...}}

event: final
data: {"response": "Revenue is...", "run_id": "run_123", "usage": {...}}
```

### Delete Session
```http
DELETE /api/session/{session_id}
```

### List Sessions
```http
GET /api/sessions
```

## 🧪 Testing

### Test MCP Connection

```bash
cd backend
uv run python -c "
import asyncio
from services.mcp_service import MCPService

async def test():
    mcp = MCPService('config/mcp_config.json')
    await mcp.initialize()
    tools = await mcp.list_tools()
    print(f'Discovered {len(tools)} tools:')
    for tool in tools:
        print(f'  - {tool[\"name\"]} ({tool[\"_mcp_server\"]})')
    await mcp.close()

asyncio.run(test())
"
```

### Test Agent

```bash
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "What data is available?"}'
```

## 🔍 Debugging

### Enable Debug Logging

```bash
# In .env
LOG_LEVEL=DEBUG
```

### View Audit Logs

```bash
tail -f backend/chat_logs.jsonl
```

### Check MCP Server

```bash
# Test MCP server directly
uv run --project /path/to/mcp/server cube-mcp-server
# Should start and listen for JSON-RPC requests on stdin
```

## 🚨 Troubleshooting

### "MCP server connection failed"

1. Check MCP server is running
2. Verify paths in `mcp_config.json`
3. Check environment variables are set
4. Look at backend logs for details

### "No response from assistant"

1. Check OpenAI API key is valid
2. Check you have credits/quota
3. Look for errors in backend logs
4. Verify assistant was created (check logs)

### Frontend won't connect

1. Check backend is running on correct port
2. Verify CORS origins in backend `.env`
3. Check `NEXT_PUBLIC_API_URL` in frontend
4. Open browser dev console for errors

## 📈 Performance

### Token Optimization

The agent uses several strategies to stay within context limits:

1. **Schema Summarization** - Reduces ~85K token schemas to ~10K
2. **Conversation Trimming** - Keeps last 2 exchanges (done by OpenAI)
3. **Prompt Caching** - System prompts cached automatically
4. **Lazy Loading** - Only fetches data when needed

### Typical Token Usage

- Turn 1: ~60-80K tokens (full schema load)
- Turn 2+: ~40-60K tokens (summarized schema)
- Context window: 128K (gpt-4o)

## 🔐 Security

### Current Status

- ✅ Audit logging to JSONL
- ✅ Session isolation
- ✅ Environment variable secrets
- ⏳ Authentication (coming)
- ⏳ RBAC (coming)
- ⏳ Rate limiting (coming)

### Production Considerations

Before deploying to production:

1. **Add Authentication** - JWT, OAuth, or similar
2. **Implement RBAC** - Control access to MCP servers
3. **Add Rate Limiting** - Prevent abuse
4. **Use HTTPS** - Secure all connections
5. **Rotate Secrets** - Regular key rotation
6. **Monitor Costs** - Track token usage
7. **Backup Logs** - Preserve audit trail

## 📚 Additional Documentation

- **[PRD.md](./PRD.md)** - Product requirements and user stories
- **[TECHNICAL_SPECS.md](./TECHNICAL_SPECS.md)** - Detailed technical specifications
- **[MCP_AGNOSTIC_CHECKLIST.md](./MCP_AGNOSTIC_CHECKLIST.md)** - Validation checklist

## 🤝 Contributing

### Code Style

- **Backend**: Python 3.10+, type hints, async/await
- **Frontend**: TypeScript, React 19, Tailwind CSS
- **Formatting**: Ruff (Python), ESLint (TypeScript)

### Architecture Principles

1. **Keep it generic** - No hardcoded data source logic
2. **Leverage OpenAI** - Use native capabilities over custom code
3. **Clean separation** - Each layer has single responsibility
4. **Test thoroughly** - Unit tests + integration tests
5. **Document clearly** - Code comments + README updates

## 📝 License

MIT

## 🙏 Acknowledgments

- **OpenAI** - Assistants API and GPT-4o
- **MCP Protocol** - Model Context Protocol specification
- **Next.js** - React framework
- **FastAPI** - Python web framework

---

**Built with ❤️ using OpenAI SDK and MCP**

For questions or issues, please file an issue on GitHub.



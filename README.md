# Analytics Agent v2

> Self-service analytics AI agent powered by OpenAI Agents SDK and Model Context Protocol (MCP)

**Version**: 2.0.0  
**Status**: 📋 Planning Phase  
**Previous Version**: [analytics-agent](../analytics-agent) (FastAPI + Function Calling)

---

## Overview

Analytics Agent v2 is a web-based AI assistant that enables users to query complex data sources using natural language. It leverages:

- **OpenAI Agents SDK** for robust agent orchestration
- **Model Context Protocol (MCP)** for generic data source integration
- **FastAPI** for backend API with streaming
- **Next.js** for modern web chat interface

**Key Features**:
- 🔌 **MCP-Agnostic**: Works with any MCP server without code changes
- 💬 **Multi-Turn Conversations**: Maintains context across follow-up questions
- ⚡ **Real-Time Streaming**: See agent's progress as it works
- 📊 **Smart Context Management**: Handles large schemas efficiently
- 🔍 **Full Observability**: View tool calls, parameters, and responses
- 📝 **Audit Logging**: Every interaction logged for compliance
- 🎯 **Session Management**: Unique IDs for tracking conversations

---

## Documentation

| Document | Description |
|----------|-------------|
| [PRD.md](./PRD.md) | Complete product requirements document |
| [TECHNICAL_SPECS.md](./TECHNICAL_SPECS.md) | Detailed implementation specifications |
| README.md | This file - project overview and quick start |

---

## Quick Start

### Prerequisites

- **Python**: ≥3.10
- **Node.js**: ≥18
- **uv**: Python package manager ([install](https://github.com/astral-sh/uv))
- **OpenAI API Key**: Get from [platform.openai.com](https://platform.openai.com)
- **MCP Server**: Running instance (e.g., Cube.js MCP server)

### Installation

```bash
# Clone repository
cd /Users/babak.bashiri/workspace/analytics-agent-v2

# Backend setup
cd backend
uv sync
cp .env.example .env
# Edit .env with your credentials

# Frontend setup
cd ../frontend
npm install

# MCP Server (if not already running)
# Example: Cube MCP server
cd /Users/babak.bashiri/workspace/data-mcp/servers/cube
uv run cube-mcp-server
```

### Configuration

**1. Environment Variables** (`.env`):
```bash
OPENAI_API_KEY=sk-...
CUBE_API_URL=http://localhost:4000
CUBE_API_SECRET=your_secret
LOG_LEVEL=INFO
```

**2. LLM Configuration** (`config/llm_config.json`):
```json
{
  "provider": "openai",
  "model": "gpt-4o",
  "temperature": 0.1,
  "api_key_env": "OPENAI_API_KEY"
}
```

**3. MCP Configuration** (`config/mcp_config.json`):
```json
{
  "servers": {
    "cube-local": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "cube-mcp-server"],
      "env": {
        "CUBE_API_URL": "${CUBE_API_URL}",
        "CUBE_API_SECRET": "${CUBE_API_SECRET}"
      }
    }
  }
}
```

### Running

```bash
# Terminal 1: Backend
cd backend
uv run uvicorn main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend
npm run dev

# Open browser
open http://localhost:3002
```

---

## Architecture

```
Web Browser (Next.js)
       │
       │ HTTP + SSE
       ▼
FastAPI Server
       │
       ├─ OpenAI Agents SDK
       │   ├─ Agent (instructions + tools)
       │   ├─ Session (conversation history)
       │   └─ Runner (execution orchestration)
       │
       ├─ MCP Service (generic client)
       │   ├─ Tool discovery
       │   ├─ Tool execution
       │   └─ Prompt fetching
       │
       └─ LLM Service (OpenAI)
              │
              ▼
         MCP Servers (stdio/HTTP)
              │
              ├─ Cube.js
              ├─ DataHub
              └─ Snowflake
```

**Key Principle**: The agent has **zero knowledge** of specific data sources. All data-specific logic lives in MCP servers.

---

## Key Learnings from v1

### What Worked Well ✅

1. **MCP-Agnostic Architecture** - Swapping data sources was seamless
2. **Schema Summarization** - Reduced 85K → 10K tokens, critical for context management
3. **Real-Time Streaming** - Users loved seeing agent's progress
4. **Tool Trace Visualization** - Debugging and transparency improved UX
5. **Session ID Generation** - Agent-controlled IDs more reliable than LLM-generated

### Challenges & Solutions 🔧

| Challenge | v1 Approach | v2 Improvement |
|-----------|-------------|----------------|
| Context limit errors | Manual trimming logic | SDK Session + aggressive summarization |
| Tool execution bugs | Manual retry loops | SDK Runner handles automatically |
| Type confusion in queries | No type info in summaries | Include types in schema summary |
| Duplicate tool calls in UI | Complex merge logic | Better event sequencing |
| Session ID duplication | LLM copied example | Agent generates unique IDs |

---

## Development Roadmap

### Phase 1: Core Agent (Weeks 1-2)
- [x] Set up project structure
- [ ] Implement MCP service layer
- [ ] Create agent factory
- [ ] Test with Cube MCP server
- [ ] Basic FastAPI endpoints

### Phase 2: Streaming & Sessions (Week 3)
- [ ] Implement SSE streaming
- [ ] Session management
- [ ] Context window optimization
- [ ] Multi-turn conversations

### Phase 3: Frontend (Week 4)
- [ ] Next.js chat interface
- [ ] Real-time updates
- [ ] Tool trace visualization
- [ ] Token usage indicator

### Phase 4: Testing & Polish (Week 5)
- [ ] Unit tests
- [ ] Integration tests
- [ ] Performance optimization
- [ ] Documentation

### Phase 5: Deployment (Week 6)
- [ ] Docker setup
- [ ] Kubernetes manifests
- [ ] CI/CD pipeline
- [ ] Production deployment

---

## Comparison: v1 vs v2

### v1 (FastAPI + OpenAI Function Calling)

**Pros**:
- ✅ Full control over execution flow
- ✅ Easy to debug (visible logic)
- ✅ No external dependencies beyond OpenAI

**Cons**:
- ❌ Manual conversation history tracking
- ❌ Custom tool execution loop (bugs prone)
- ❌ Manual context window management
- ❌ No built-in tracing/observability

**Lines of Code**: ~960 (main.py alone)

### v2 (OpenAI Agents SDK)

**Pros**:
- ✅ SDK handles conversation history automatically
- ✅ Robust tool execution with retries
- ✅ Built-in tracing and observability
- ✅ Session management included
- ✅ Better error handling

**Cons**:
- ⚠️ Less control (SDK abstracts details)
- ⚠️ Requires understanding SDK primitives

**Expected LOC**: ~400-500 (main logic)

### When to Use Each

**Use v1 (Manual) if:**
- You need full control over execution
- You want to understand every detail
- You're prototyping or learning

**Use v2 (SDK) if:**
- You want production-ready robustness
- You value maintainability over control
- You need built-in observability
- You're building for scale

---

## Testing

### Unit Tests

```bash
cd backend
uv run pytest tests/test_mcp_service.py -v
uv run pytest tests/test_agent.py -v
```

### Integration Tests

```bash
uv run pytest tests/test_e2e.py -v
```

### Manual Testing

```bash
# Test MCP connection
curl http://localhost:8000/api/mcp/tools

# Test chat endpoint
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What data is available?"}'
```

---

## Troubleshooting

### Backend won't start

**Error**: `ModuleNotFoundError: No module named 'agents'`

**Fix**:
```bash
cd backend
uv sync
```

### MCP connection fails

**Error**: `MCP connection test failed`

**Check**:
1. MCP server is running: `lsof -ti:3001`
2. Environment variables are set: `cat .env`
3. Config is correct: `cat config/mcp_config.json`

**Fix**:
```bash
# Restart MCP server
cd /path/to/mcp-server
uv run cube-mcp-server
```

### Context limit exceeded

**Error**: `context_length_exceeded`

**Cause**: Schema too large + long conversation

**Fix**: Schema summarization should handle this. If still occurring:
1. Check schema summary is being used (turn 2+)
2. Verify context trimming is working
3. Consider shorter exchanges or new conversation

### Tool calls showing as "error"

**Check**:
1. MCP server logs: `tail -f /tmp/mcp-server.log`
2. Tool parameters are valid
3. MCP server has access to data source

---

## Contributing

### Code Style

```bash
# Format code
uv run ruff format .

# Lint
uv run ruff check .

# Type check
uv run mypy .
```

### Adding New MCP Servers

1. Add server config to `config/mcp_config.json`:
```json
{
  "servers": {
    "my-server": {
      "type": "stdio",
      "command": "my-mcp-server",
      "args": [],
      "env": {}
    }
  }
}
```

2. Restart backend - agent will auto-discover tools

3. No code changes needed! 🎉

---

## FAQ

### Q: How is this different from v1?

**A**: v2 uses OpenAI Agents SDK for orchestration instead of manual loops. This provides better robustness, built-in session management, and less code to maintain.

### Q: Can I use a different LLM provider?

**A**: Currently OpenAI only. Future versions may support Anthropic, Cohere, etc. through provider abstraction.

### Q: How do I add a new data source?

**A**: Create or deploy an MCP server for your data source, add it to `mcp_config.json`. The agent automatically discovers and uses the new tools.

### Q: Why MCP instead of direct API calls?

**A**: MCP provides a standard protocol for tool discovery, schema inspection, and execution. This makes the agent truly generic - it works with any MCP-compatible data source without code changes.

### Q: How much does it cost per query?

**A**: Depends on:
- Model: gpt-4o ~$0.01-0.05 per query
- Schema size: First query more expensive (full schema)
- Conversation length: Longer = more context = more cost

Typical: $0.02-0.10 per multi-turn conversation.

### Q: Is my data secure?

**A**: 
- Data never leaves your infrastructure (MCP servers control access)
- Agent only sees what MCP servers return
- All queries logged for audit
- Add authentication in production (future)

---

## Resources

### Documentation
- [OpenAI Agents SDK Docs](https://platform.openai.com/docs/agents) (when available)
- [Model Context Protocol Spec](https://modelcontextprotocol.io)
- [FastAPI Docs](https://fastapi.tiangolo.com)
- [Next.js Docs](https://nextjs.org/docs)

### Related Projects
- [analytics-agent](../analytics-agent) - v1 implementation
- [data-mcp](../data-mcp) - Cube.js MCP server
- [mcp-servers](../mcp-servers) - Other MCP servers

### Support
- GitHub Issues: [Link to repo]
- Slack: #analytics-agent
- Email: data-team@example.com

---

## License

MIT

---

## Acknowledgments

Built by the Data Engineering team, incorporating learnings from:
- v1 implementation (FastAPI + Function Calling)
- Production usage feedback from 50+ users
- OpenAI Agents SDK best practices
- MCP protocol community

Special thanks to all the v1 users who helped us identify and fix edge cases! 🙏

---

**Status**: 📋 Ready to implement

**Next Step**: Review [TECHNICAL_SPECS.md](./TECHNICAL_SPECS.md) and start Phase 1 implementation.


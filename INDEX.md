# Analytics Agent v2 - Documentation Index

**Quick navigation to all documentation**

---

## 🚀 Getting Started

**New to Analytics Agent? Start here:**

1. **[GETTING_STARTED.md](./GETTING_STARTED.md)** ⭐️
   - Complete setup guide
   - First-time configuration
   - Step-by-step installation
   - Troubleshooting common issues

2. **[README_V2.md](./README_V2.md)**
   - Project overview
   - Feature list
   - Quick start
   - Architecture overview

3. **[start.sh](./start.sh)**
   - One-command startup script
   - Automated setup

---

## 📖 Core Documentation

### Product & Design

- **[PRD.md](./PRD.md)**
  - Product requirements
  - User stories
  - Success criteria
  - Design principles

- **[TECHNICAL_SPECS.md](./TECHNICAL_SPECS.md)**
  - Detailed technical specifications
  - Implementation guide
  - Code examples
  - Best practices

- **[MIGRATION_FROM_V1.md](./MIGRATION_FROM_V1.md)**
  - Differences from v1
  - Migration guide
  - What's new

### Architecture

- **[MCP_AGNOSTIC_CHECKLIST.md](./MCP_AGNOSTIC_CHECKLIST.md)**
  - Validation checklist
  - Design principles
  - Code review guidelines
  - Anti-patterns to avoid

- **[IMPLEMENTATION_SUMMARY.md](./IMPLEMENTATION_SUMMARY.md)** ⭐️
  - What was built
  - Key decisions
  - Performance characteristics
  - Next steps

---

## 🛠️ Technical Reference

### API Documentation

- **[API_REFERENCE.md](./API_REFERENCE.md)**
  - REST API endpoints
  - Request/response formats
  - Event types (SSE)
  - Code examples

### Component Documentation

- **[backend/README.md](./backend/README.md)**
  - Backend setup
  - Configuration
  - Development guide
  - Deployment

- **[frontend/README.md](./frontend/README.md)**
  - Frontend setup
  - Component structure
  - Styling guide
  - Development

---

## 📦 Deployment

### Local Development

1. Follow [GETTING_STARTED.md](./GETTING_STARTED.md)
2. Run `./start.sh` (automated)
3. Or manually:
   ```bash
   cd backend && uv run python main.py &
   cd frontend && npm run dev
   ```

### Docker

```bash
# Copy environment file
cp backend/.env.example backend/.env
# Edit with your OPENAI_API_KEY

# Start services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

See: [docker-compose.yml](./docker-compose.yml)

### Production

See deployment section in [README_V2.md](./README_V2.md#deployment)

---

## 🔧 Configuration

### Backend

- **`.env`** - Environment variables (API keys, ports)
- **`config/mcp_config.json`** - MCP server configuration
- **`config/llm_config.json`** - LLM model settings
- **`prompts/agent_prompts.md`** - Agent instructions

### Frontend

- **`.env.local`** - Frontend environment variables
- **`next.config.js`** - Next.js configuration
- **`tailwind.config.js`** - Tailwind CSS settings

---

## 📚 Learning Path

### For Product Managers

1. Read [PRD.md](./PRD.md) - Understand requirements
2. Read [README_V2.md](./README_V2.md) - See what's built
3. Follow [GETTING_STARTED.md](./GETTING_STARTED.md) - Try it out

### For Developers

1. Read [TECHNICAL_SPECS.md](./TECHNICAL_SPECS.md) - Understand architecture
2. Read [IMPLEMENTATION_SUMMARY.md](./IMPLEMENTATION_SUMMARY.md) - See how it's built
3. Read [MCP_AGNOSTIC_CHECKLIST.md](./MCP_AGNOSTIC_CHECKLIST.md) - Learn design principles
4. Follow [GETTING_STARTED.md](./GETTING_STARTED.md) - Set up locally
5. Read [API_REFERENCE.md](./API_REFERENCE.md) - Understand API

### For Operators

1. Follow [GETTING_STARTED.md](./GETTING_STARTED.md) - Initial setup
2. Review security section in [README_V2.md](./README_V2.md#security)
3. Set up monitoring (see [IMPLEMENTATION_SUMMARY.md](./IMPLEMENTATION_SUMMARY.md))

---

## 🎯 Key Concepts

### OpenAI Assistants API

The agent uses OpenAI's Assistants API for:
- Conversation management (Threads)
- Tool execution (Function Calling)
- Agent orchestration (Assistants)

**Why?** Leverage native OpenAI capabilities instead of custom code.

See: [TECHNICAL_SPECS.md - OpenAI Integration](./TECHNICAL_SPECS.md#openai-agents-sdk-integration)

### Model Context Protocol (MCP)

Generic protocol for connecting to data sources.

**Key principle**: Agent has ZERO hardcoded knowledge of data sources.

See: [MCP_AGNOSTIC_CHECKLIST.md](./MCP_AGNOSTIC_CHECKLIST.md)

### Generic Architecture

Can swap data sources by changing configuration only.

**Example**: Replace Cube with DataHub without code changes.

See: [PRD.md - MCP Integration](./PRD.md#mcp-integration)

---

## 🧪 Testing

### Manual Testing

```bash
# Test MCP connection
cd backend
uv run python -c "
import asyncio
from services.mcp_service import MCPService

async def test():
    mcp = MCPService('config/mcp_config.json')
    await mcp.initialize()
    tools = await mcp.list_tools()
    print(f'Tools: {len(tools)}')
    await mcp.close()

asyncio.run(test())
"

# Test API
curl http://localhost:8000/health
curl http://localhost:8000/api/tools

# Test chat
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message":"What data is available?"}'
```

### Integration Testing

1. Start backend and frontend
2. Open http://localhost:3000
3. Ask: "What data is available?"
4. Verify tool execution trace appears
5. Check response quality

---

## 🐛 Troubleshooting

### Quick Fixes

**Backend won't start**
```bash
cd backend
uv sync  # Reinstall dependencies
python -c "import openai; print(openai.__version__)"  # Check OpenAI SDK
```

**MCP connection failed**
```bash
# Check MCP server directly
uv run --project /path/to/mcp/server <command>
```

**Frontend errors**
```bash
cd frontend
rm -rf node_modules .next
npm install
npm run dev
```

### Detailed Troubleshooting

See [GETTING_STARTED.md - Common Issues](./GETTING_STARTED.md#common-issues)

---

## 📊 Project Structure

```
analytics-agent/
├── backend/              # Python backend
│   ├── main.py          # FastAPI app
│   ├── services/        # MCP & Agent services
│   ├── utils/           # Session, schema utils
│   ├── config/          # Configuration files
│   └── prompts/         # Agent instructions
├── frontend/            # Next.js frontend
│   ├── app/            # Pages & components
│   └── package.json    # Dependencies
├── *.md                # Documentation
├── docker-compose.yml  # Docker setup
└── start.sh           # Quick start script
```

---

## 🤝 Contributing

### Code Style

- **Backend**: Python 3.10+, type hints, async/await
- **Frontend**: TypeScript, React 19, Tailwind
- **Documentation**: Markdown with examples

### Architecture Principles

1. **OpenAI First** - Use native capabilities
2. **MCP Agnostic** - No hardcoded data sources
3. **Clean Code** - Single responsibility
4. **Well Documented** - Code + README

### Before Submitting

- [ ] Code follows style guide
- [ ] Tests pass
- [ ] Documentation updated
- [ ] MCP-agnostic design validated

See: [MCP_AGNOSTIC_CHECKLIST.md](./MCP_AGNOSTIC_CHECKLIST.md)

---

## 📞 Support

### Documentation

- **This index** - Navigation
- **[GETTING_STARTED.md](./GETTING_STARTED.md)** - Setup help
- **[README_V2.md](./README_V2.md)** - General docs
- **[API_REFERENCE.md](./API_REFERENCE.md)** - API docs

### Community

- File issues on GitHub
- Check existing documentation
- Review troubleshooting guides

---

## 🗺️ Roadmap

### Phase 1: MVP ✅ (Current)

- ✅ OpenAI Assistants API integration
- ✅ Generic MCP support
- ✅ Real-time streaming
- ✅ Session management
- ✅ Audit logging

### Phase 2: Production

- ⏳ Authentication (JWT)
- ⏳ RBAC
- ⏳ Rate limiting
- ⏳ Result caching
- ⏳ Monitoring

### Phase 3: Advanced

- ⏳ Visualizations
- ⏳ Collaboration
- ⏳ Scheduled queries
- ⏳ Advanced AI features

See: [IMPLEMENTATION_SUMMARY.md - Next Steps](./IMPLEMENTATION_SUMMARY.md#next-steps)

---

## 📄 License

MIT

---

## 🙏 Acknowledgments

- **OpenAI** - Assistants API
- **MCP Protocol** - Model Context Protocol
- **Next.js** - React framework
- **FastAPI** - Python web framework

---

**Last Updated**: October 2025  
**Version**: 2.0.0

Need help? Start with [GETTING_STARTED.md](./GETTING_STARTED.md)



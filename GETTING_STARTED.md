# Getting Started with Analytics Agent v2

Complete setup guide for first-time users.

## Prerequisites

### Required
- Python 3.10 or higher
- Node.js 18 or higher
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))
- Running MCP server (e.g., Cube MCP)

### Optional
- Docker (for containerized deployment)
- Git (for version control)

## Step 1: Clone and Setup

```bash
# Navigate to the analytics-agent directory
cd /path/to/analytics-agent

# Or clone if needed
# git clone <repository-url>
# cd analytics-agent
```

## Step 2: Backend Setup

### 2.1 Install Python Dependencies

```bash
cd backend

# Option A: Using uv (recommended)
pip install uv
uv sync

# Option B: Using pip
pip install -e .
```

### 2.2 Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your details
nano .env  # or use your preferred editor
```

**Required variables:**
```bash
OPENAI_API_KEY=sk-...  # Your OpenAI API key
```

**Optional (with defaults):**
```bash
HOST=0.0.0.0
PORT=8000
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3002
LOG_LEVEL=INFO
CHAT_LOG_PATH=./chat_logs.jsonl
```

### 2.3 Configure MCP Servers

Edit `config/mcp_config.json`:

```json
{
  "servers": {
    "cube-local": {
      "type": "stdio",
      "command": "uv",
      "args": [
        "run",
        "--project",
        "/Users/YOUR_USERNAME/path/to/cube-mcp-server",
        "cube-mcp-server"
      ],
      "env": {
        "CUBE_API_URL": "http://localhost:4000",
        "CUBE_API_SECRET": "${CUBE_API_SECRET}"
      }
    }
  }
}
```

**Important:**
- Update the project path to your actual MCP server location
- Add `CUBE_API_SECRET` to your `.env` file if needed
- You can add multiple MCP servers by adding more entries

### 2.4 Test MCP Connection

```bash
# Quick test
uv run python -c "
import asyncio
from services.mcp_service import MCPService

async def test():
    mcp = MCPService('config/mcp_config.json')
    await mcp.initialize()
    tools = await mcp.list_tools()
    print(f'✅ Discovered {len(tools)} tools')
    for tool in tools:
        print(f'  - {tool[\"name\"]}')
    await mcp.close()

asyncio.run(test())
"
```

**Expected output:**
```
✅ Discovered 4 tools
  - describe_data
  - read_data
  - generate_sql
  - log_chat
```

### 2.5 Start Backend

```bash
uv run python main.py
```

**Expected output:**
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     MCP service initialized with 1 server(s)
INFO:     Session manager initialized
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

**Test it:**
```bash
curl http://localhost:8000/health
# Should return: {"status":"healthy","mcp_servers":1,"active_sessions":0}
```

## Step 3: Frontend Setup

Open a **new terminal window**.

### 3.1 Install Node Dependencies

```bash
cd frontend
npm install
```

### 3.2 Configure Environment

```bash
# Copy example file
cp .env.local.example .env.local

# Edit if your backend is on a different port
nano .env.local
```

**Default (should work as-is):**
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 3.3 Start Frontend

```bash
npm run dev
```

**Expected output:**
```
▲ Next.js 15.0.0
- Local:        http://localhost:3000
- Network:      http://192.168.1.x:3000

✓ Ready in 2.1s
```

## Step 4: Use the Agent

### 4.1 Open Browser

Navigate to: **http://localhost:3000**

You should see the Analytics Agent interface.

### 4.2 Try Example Questions

**Start with exploration:**
```
What data is available?
```

The agent will:
1. Discover tools from MCP server
2. Call `describe_data` to get schema
3. Present available data

**Ask specific questions:**
```
What is the total revenue for Q3 2025?
```

```
Show me top 10 customers by revenue
```

```
What was the revenue trend over the last 6 months?
```

### 4.3 Understand the Flow

1. **You type a question** → Frontend sends to backend
2. **Backend creates session** → Generates session ID
3. **Agent initializes** → Discovers MCP tools
4. **Agent plans** → Decides which tools to call
5. **Tools execute** → MCP server queries data
6. **Agent responds** → Formatted answer with data

You'll see each step in real-time!

## Step 5: Monitor and Debug

### View Backend Logs

```bash
# In the backend terminal, you'll see:
INFO:     Session created: session_20251014_a3f8c2d1
INFO:     Created assistant <id> with 4 tools
INFO:     Created thread: thread_<id>
```

### View Audit Logs

```bash
cd backend
tail -f chat_logs.jsonl
```

Every interaction is logged in JSON format for compliance.

### Check Browser Console

Open browser dev tools (F12) to see:
- SSE events being received
- Any JavaScript errors
- Network requests

## Common Issues

### Backend won't start

**Issue:** `ModuleNotFoundError` or import errors

**Solution:**
```bash
cd backend
uv sync  # Reinstall dependencies
```

**Issue:** `MCP server connection failed`

**Solution:**
- Check MCP server path in `mcp_config.json`
- Verify MCP server is installed: `uv run --project /path/to/server <command> --help`
- Check environment variables are set

### Frontend won't connect

**Issue:** `Failed to fetch` error

**Solution:**
- Check backend is running: `curl http://localhost:8000/health`
- Verify `NEXT_PUBLIC_API_URL` in `.env.local`
- Check CORS settings in backend `.env`

### No response from agent

**Issue:** Agent hangs or returns errors

**Solution:**
- Check OpenAI API key is valid
- Verify you have quota/credits: https://platform.openai.com/usage
- Look at backend logs for errors
- Try a simpler question first

### Tools not discovered

**Issue:** "No tools available" error

**Solution:**
- Test MCP connection (see Step 2.4)
- Check MCP server is running
- Verify `mcp_config.json` syntax is valid
- Look for errors in backend logs

## Next Steps

### Customize Agent Prompts

Edit `backend/prompts/agent_prompts.md` to customize how the agent behaves.

### Add More MCP Servers

Edit `backend/config/mcp_config.json`:

```json
{
  "servers": {
    "cube-local": { ... },
    "snowflake-prod": {
      "type": "http",
      "url": "https://snowflake-mcp.example.com",
      "headers": {
        "Authorization": "Bearer ${SNOWFLAKE_TOKEN}"
      }
    }
  }
}
```

The agent will automatically discover and use tools from all servers!

### Change LLM Model

Edit `backend/config/llm_config.json`:

```json
{
  "model": "gpt-4-turbo",  // or gpt-4, gpt-3.5-turbo
  "temperature": 0.2
}
```

### Deploy to Production

See [README_V2.md](./README_V2.md) for production deployment guide.

## Getting Help

### Check Documentation

- [README_V2.md](./README_V2.md) - Full documentation
- [PRD.md](./PRD.md) - Product requirements
- [TECHNICAL_SPECS.md](./TECHNICAL_SPECS.md) - Technical details

### Debug Mode

Enable verbose logging:

```bash
# In backend/.env
LOG_LEVEL=DEBUG
```

Restart backend to see detailed logs.

### Test Each Component

**Test OpenAI connection:**
```python
from openai import OpenAI
client = OpenAI()  # Uses OPENAI_API_KEY from env
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Hello!"}]
)
print(response.choices[0].message.content)
```

**Test MCP server directly:**
```bash
cd /path/to/mcp/server
uv run <server-command>
# Should start and wait for JSON-RPC input
```

## Success!

If you can:
1. ✅ Start backend without errors
2. ✅ Start frontend and see UI
3. ✅ Ask "What data is available?" and get response
4. ✅ See tool calls in UI

You're all set! 🎉

Start exploring your data with natural language!



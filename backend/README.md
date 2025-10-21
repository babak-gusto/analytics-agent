# Analytics Agent Backend

OpenAI Assistants API + FastAPI + MCP

## Installation

```bash
# Install uv (recommended)
pip install uv

# Install dependencies
uv sync

# Or use pip
pip install -e .
```

## Configuration

### 1. Environment Variables

Create `.env` file:

```bash
cp .env.example .env
```

Edit `.env`:

```bash
OPENAI_API_KEY=sk-...
HOST=0.0.0.0
PORT=8000
ALLOWED_ORIGINS=http://localhost:3000
LOG_LEVEL=INFO
CHAT_LOG_PATH=./chat_logs.jsonl
MCP_CONFIG_PATH=./config/mcp_config.json
```

### 2. MCP Configuration

Edit `config/mcp_config.json` with your MCP servers:

```json
{
  "servers": {
    "your-server": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "--project", "/path/to/server", "server-command"],
      "env": {
        "API_URL": "http://localhost:4000",
        "API_SECRET": "${SECRET_FROM_ENV}"
      }
    }
  }
}
```

### 3. LLM Configuration

Edit `config/llm_config.json` if needed:

```json
{
  "provider": "openai",
  "model": "gpt-4o",
  "temperature": 0.1,
  "max_tokens": 4096
}
```

## Running

### Development

```bash
uv run python main.py
```

Server starts on http://localhost:8000

### Production

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

## Project Structure

```
backend/
├── main.py              # FastAPI app + endpoints
├── services/
│   ├── mcp_service.py   # Generic MCP client
│   └── agent_service.py # OpenAI Assistants wrapper
├── utils/
│   ├── session_manager.py    # Sessions + audit logging
│   └── schema_summarizer.py  # Token optimization
├── config/
│   ├── mcp_config.json  # MCP servers
│   └── llm_config.json  # LLM settings
├── prompts/
│   └── agent_prompts.md # Agent instructions
├── pyproject.toml       # Dependencies
└── .env                 # Secrets
```

## API Endpoints

### Health Check

```http
GET /health
```

### List Tools

```http
GET /api/tools
```

### Chat (Streaming)

```http
POST /api/chat/stream
Content-Type: application/json

{
  "message": "Your question",
  "session_id": "optional-session-id"
}
```

Returns Server-Sent Events stream.

### Delete Session

```http
DELETE /api/session/{session_id}
```

### List Sessions

```http
GET /api/sessions
```

## Development

### Testing MCP Connection

```python
import asyncio
from services.mcp_service import MCPService

async def test():
    mcp = MCPService('config/mcp_config.json')
    await mcp.initialize()
    tools = await mcp.list_tools()
    print(f'Discovered {len(tools)} tools')
    await mcp.close()

asyncio.run(test())
```

### Logging

Logs are written to:
- Console (stdout/stderr)
- `chat_logs.jsonl` (audit log)

Set `LOG_LEVEL=DEBUG` for verbose logging.

## Deployment

### Docker

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install uv
RUN pip install uv

# Copy dependencies
COPY pyproject.toml ./
RUN uv sync

# Copy application
COPY . .

# Run
CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment Variables

For production, set:
- `OPENAI_API_KEY` (required)
- `CUBE_API_SECRET` (if using Cube MCP)
- `LOG_LEVEL=INFO`
- `ALLOWED_ORIGINS` (comma-separated)

## Troubleshooting

### MCP Connection Issues

1. Check MCP server is in PATH
2. Verify `mcp_config.json` paths
3. Test MCP server directly
4. Check environment variables

### OpenAI Issues

1. Verify API key is valid
2. Check you have quota/credits
3. Look for errors in logs

### Performance Issues

1. Check token usage in logs
2. Consider schema summarization
3. Monitor MCP server response times



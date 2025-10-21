# Troubleshooting Guide

## Issue: Agent Stuck on "Thinking..."

### Symptoms
- User asks a question
- UI shows "thinking..." indefinitely
- No response after several minutes

### Root Causes & Fixes

#### 1. Missing MCP "initialized" Notification ✅ FIXED
**Problem:** After sending the `initialize` request to the MCP server, we weren't sending the required `notifications/initialized` notification. This caused the MCP server to reject subsequent `tools/list` requests with error `-32602: Invalid request parameters`.

**Solution:** Added the `initialized` notification after the initialize handshake in `backend/services/mcp_service.py`:

```python
# Send initialized notification (required by MCP protocol)
initialized_notif = {
    "jsonrpc": "2.0",
    "method": "notifications/initialized"
}
self.process.stdin.write(json.dumps(initialized_notif) + "\n")
self.process.stdin.flush()
```

**Location:** `backend/services/mcp_service.py:86-92`

#### 2. Schema Size Exceeding OpenAI Limit ✅ FIXED
**Problem:** The `describe_data` tool was returning a 686KB schema, but OpenAI has a 512KB limit for tool outputs. This caused the error:
```
'tool_outputs' too large: the combined tool outputs must be less than 512kb.
```

**Solution:** Implemented automatic schema summarization in `backend/services/agent_service.py`:

```python
# Summarize large outputs (OpenAI has 512KB limit)
output_str = json.dumps(result)

if len(output_str) > 400000:  # 400KB threshold
    logger.warning(f"Tool {function_name} output is {len(output_str)} bytes, summarizing...")
    from utils.schema_summarizer import summarize_schema
    if function_name == "describe_data" and "cubes" in result:
        summary = summarize_schema(result)
        output = json.dumps({"ok": True, "summary": summary, "note": "Full schema summarized"})
        logger.info(f"Summarized to {len(output)} bytes ({len(output)//1024}KB)")
```

**Result:** 686KB schema → ~12KB summarized output

**Location:** `backend/services/agent_service.py:312-322`

#### 3. Tool Discovery Failures ✅ FIXED
**Problem:** The `tools/list` MCP request was failing because we weren't following the correct MCP initialization sequence.

**Solution:** Fixed by implementing #1 above. The correct sequence is:
1. Client sends `initialize` request
2. Server responds with `initialize` response
3. Client sends `notifications/initialized` notification
4. Now `tools/list` and other requests work

### Verification

You can verify the fixes are working by checking the logs:

```bash
# Should show successful initialization and summarization
tail -50 /tmp/analytics-backend-v3.log | grep -E "initialize|summarizing|Summarized"
```

Expected output:
```
MCP server initialized: {'protocolVersion': '2024-11-05', ...}
Tool describe_data output is 686916 bytes, summarizing...
Summarized to 12345 bytes (12KB)
```

### Testing

Test the agent is working:

```bash
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message":"What data is available?","session_id":null}' \
  --max-time 45
```

You should see:
- `event: session_start`
- `event: agent_ready` with `tools_count: 5`
- `event: tool_call` with `tool: describe_data`
- `event: tool_response` with success
- `event: final` with a complete response

## Common Issues

### Frontend Not Connecting to Backend

**Check:**
1. Backend is running: `curl http://localhost:8000/health`
2. Frontend environment is correct: `NEXT_PUBLIC_API_URL=http://localhost:8000`
3. CORS is enabled for `localhost:3000`

### MCP Server Connection Failures

**Check:**
1. MCP server is configured in `backend/config/mcp_config.json`
2. Environment variables are set (e.g., `CUBE_API_SECRET`)
3. The Cube API is accessible at the configured URL

### OpenAI API Errors

**Check:**
1. `OPENAI_API_KEY` is set in `backend/.env`
2. API key has sufficient quota
3. Model `gpt-4o` is available in your account

## Logs Location

- Backend: `/tmp/analytics-backend-v3.log` (or latest)
- Frontend: `/tmp/analytics-frontend-final.log`
- Backend PID: `/tmp/analytics-backend.pid`
- Frontend PID: `/tmp/analytics-frontend.pid`

## Restart Services

```bash
# Kill and restart backend
kill $(cat /tmp/analytics-backend.pid 2>/dev/null)
cd /path/to/analytics-agent/backend
uv run uvicorn main:app --host 0.0.0.0 --port 8000 > /tmp/analytics-backend.log 2>&1 &

# Kill and restart frontend
kill $(cat /tmp/analytics-frontend.pid 2>/dev/null)
cd /path/to/analytics-agent/frontend
npm run dev > /tmp/analytics-frontend.log 2>&1 &
```



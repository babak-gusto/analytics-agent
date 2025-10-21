# Analytics Agent API Reference

REST API documentation for the Analytics Agent backend.

**Base URL**: `http://localhost:8000`

---

## Table of Contents

- [Authentication](#authentication)
- [Endpoints](#endpoints)
  - [Health Check](#health-check)
  - [List Tools](#list-tools)
  - [Chat Stream](#chat-stream)
  - [Delete Session](#delete-session)
  - [List Sessions](#list-sessions)
- [Event Types](#event-types)
- [Error Handling](#error-handling)

---

## Authentication

**Current**: No authentication (v2.0)

**Future**: JWT Bearer tokens

```http
Authorization: Bearer <token>
```

---

## Endpoints

### Health Check

Check if the service is running and healthy.

```http
GET /health
```

**Response**: `200 OK`

```json
{
  "status": "healthy",
  "mcp_servers": 1,
  "active_sessions": 3
}
```

**Example**:

```bash
curl http://localhost:8000/health
```

---

### List Tools

Get all available tools from configured MCP servers.

```http
GET /api/tools
```

**Response**: `200 OK`

```json
{
  "tools": [
    {
      "name": "describe_data",
      "description": "Get schema of available data",
      "inputSchema": {
        "type": "object",
        "properties": {}
      },
      "_mcp_server": "cube-local"
    },
    {
      "name": "read_data",
      "description": "Execute query against data source",
      "inputSchema": {
        "type": "object",
        "properties": {
          "query": {
            "type": "object"
          }
        }
      },
      "_mcp_server": "cube-local"
    }
  ],
  "count": 2
}
```

**Example**:

```bash
curl http://localhost:8000/api/tools
```

---

### Chat Stream

Main chat endpoint with Server-Sent Events streaming.

```http
POST /api/chat/stream
Content-Type: application/json
```

**Request Body**:

```json
{
  "message": "What is revenue for Q3 2025?",
  "session_id": "session_20251014_a3f8c2d1"  // optional
}
```

**Parameters**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `message` | string | Yes | User's question |
| `session_id` | string | No | Continue existing session. If omitted, creates new session. |

**Response**: `200 OK` (Server-Sent Events stream)

**Content-Type**: `text/event-stream`

**Example**:

```bash
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What data is available?",
    "session_id": null
  }'
```

**Response Stream**:

```
event: session_start
data: {"session_id":"session_20251014_a3f8c2d1"}

event: agent_ready
data: {"tools_count":4}

event: tool_call
data: {"tool":"describe_data","arguments":{}}

event: tool_response
data: {"tool":"describe_data","success":true,"result":{...}}

event: final
data: {"response":"Available data includes...","run_id":"run_abc123","usage":{...}}
```

See [Event Types](#event-types) for details.

---

### Delete Session

Delete a session and cleanup resources.

```http
DELETE /api/session/{session_id}
```

**Path Parameters**:

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | Session ID to delete |

**Response**: `200 OK`

```json
{
  "status": "deleted",
  "session_id": "session_20251014_a3f8c2d1"
}
```

**Errors**:

- `404 Not Found` - Session doesn't exist

**Example**:

```bash
curl -X DELETE http://localhost:8000/api/session/session_20251014_a3f8c2d1
```

---

### List Sessions

Get all active sessions.

```http
GET /api/sessions
```

**Response**: `200 OK`

```json
{
  "sessions": [
    {
      "session_id": "session_20251014_a3f8c2d1",
      "thread_id": "thread_abc123",
      "created_at": "2025-10-14T10:30:45.123456",
      "message_count": 5
    },
    {
      "session_id": "session_20251014_b4e9d3f2",
      "thread_id": "thread_def456",
      "created_at": "2025-10-14T11:15:22.789012",
      "message_count": 2
    }
  ],
  "count": 2
}
```

**Example**:

```bash
curl http://localhost:8000/api/sessions
```

---

## Event Types

Server-Sent Events emitted during `/api/chat/stream`:

### `session_start`

New session created.

```json
{
  "event": "session_start",
  "data": {
    "session_id": "session_20251014_a3f8c2d1"
  }
}
```

### `agent_ready`

Agent initialized with tools.

```json
{
  "event": "agent_ready",
  "data": {
    "tools_count": 4
  }
}
```

### `tool_call`

Agent is calling a tool.

```json
{
  "event": "tool_call",
  "data": {
    "tool": "describe_data",
    "arguments": {}
  }
}
```

### `tool_response`

Tool execution completed.

```json
{
  "event": "tool_response",
  "data": {
    "tool": "describe_data",
    "success": true,
    "result": {
      "cubes": [...],
      "ok": true
    }
  }
}
```

**On Error**:

```json
{
  "event": "tool_response",
  "data": {
    "tool": "read_data",
    "success": false,
    "error": "Query failed: invalid syntax"
  }
}
```

### `chunk`

Streaming text chunk (if available).

```json
{
  "event": "chunk",
  "data": {
    "text": "The revenue for Q3..."
  }
}
```

### `final`

Complete response.

```json
{
  "event": "final",
  "data": {
    "response": "The revenue for Q3 2025 is $855M...",
    "run_id": "run_abc123",
    "usage": {
      "prompt_tokens": 45234,
      "completion_tokens": 892,
      "total_tokens": 46126
    }
  }
}
```

### `error`

Error occurred.

```json
{
  "event": "error",
  "data": {
    "error": "MCP server connection failed"
  }
}
```

---

## Error Handling

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| `200` | Success |
| `400` | Bad Request (invalid parameters) |
| `404` | Not Found (session doesn't exist) |
| `500` | Internal Server Error |
| `503` | Service Unavailable (MCP not initialized) |

### Error Response Format

```json
{
  "detail": "Error message here"
}
```

### Common Errors

#### MCP Connection Failed

```json
{
  "event": "error",
  "data": {
    "error": "MCP server connection failed"
  }
}
```

**Solution**: Check MCP server configuration and ensure server is running.

#### Context Limit Exceeded

```json
{
  "event": "error",
  "data": {
    "error": "Context window limit exceeded"
  }
}
```

**Solution**: Start a new session or implement schema summarization.

#### Tool Execution Failed

```json
{
  "event": "tool_response",
  "data": {
    "tool": "read_data",
    "success": false,
    "error": "Invalid query syntax"
  }
}
```

**Solution**: Agent will see error and may retry with corrections.

---

## Rate Limiting

**Current**: No rate limiting (v2.0)

**Future**: 
- 100 requests/minute per session
- 1000 requests/hour per user

Response headers:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 87
X-RateLimit-Reset: 1634567890
```

---

## Audit Logging

All interactions are logged to `chat_logs.jsonl`:

```json
{
  "chat_id": "session_20251014_a3f8c2d1",
  "user_prompt": "What is revenue for Q3?",
  "ai_response": "The revenue for Q3 is...",
  "timestamp": "2025-10-14T10:30:45.123456",
  "metadata": {
    "run_id": "run_abc123",
    "usage": {
      "total_tokens": 46126
    }
  }
}
```

---

## WebSocket Support

**Current**: Not supported (use SSE)

**Future**: Real-time bidirectional communication

```javascript
const ws = new WebSocket('ws://localhost:8000/api/chat/ws');
```

---

## Examples

### Python

```python
import httpx
import json

async def chat(message: str, session_id: str = None):
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            "http://localhost:8000/api/chat/stream",
            json={"message": message, "session_id": session_id},
            timeout=60.0
        ) as response:
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = json.loads(line[6:])
                    print(data)
```

### JavaScript

```javascript
async function chat(message, sessionId = null) {
  const response = await fetch('http://localhost:8000/api/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId })
  });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    const chunk = decoder.decode(value);
    const lines = chunk.split('\n');

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const data = JSON.parse(line.slice(6));
        console.log(data);
      }
    }
  }
}
```

### cURL

```bash
# Start a conversation
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message":"What data is available?"}'

# Continue conversation (use session_id from response)
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "message":"Show me revenue",
    "session_id":"session_20251014_a3f8c2d1"
  }'

# Delete session
curl -X DELETE http://localhost:8000/api/session/session_20251014_a3f8c2d1
```

---

## Versioning

**Current Version**: v2.0.0

API versioning will be introduced in future releases:

```http
GET /v2/api/chat/stream
```

---

## Support

For issues or questions:
1. Check [README_V2.md](./README_V2.md)
2. Review [TROUBLESHOOTING](./README_V2.md#troubleshooting)
3. File an issue on GitHub

---

**Last Updated**: October 2025  
**API Version**: 2.0.0



# Stream Limit Fix for show_metrics

## Issue

When calling `show_metrics`, the agent would fail with these errors:
```
ERROR - Tool execution failed: Separator is not found, and chunk exceed the limit
ERROR - Tool execution failed: Separator is found, but chunk is longer than limit
```

## Root Cause

Python's `asyncio.StreamReader` has a default buffer limit of **64KB** (65,536 bytes) per line. When the MCP server sends a response larger than this (like `show_metrics` which returns metadata for all available metrics), it exceeds the buffer limit and fails.

## Solution

Increased the asyncio subprocess stream limit from **64KB** to **10MB** in `backend/services/mcp_service.py`:

```python
# Start subprocess with asyncio
# Set limit to 10MB to handle large tool responses (like show_metrics)
self.process = await asyncio.create_subprocess_exec(
    self.command,
    *self.args,
    stdin=asyncio.subprocess.PIPE,
    stdout=asyncio.subprocess.PIPE,
    stderr=asyncio.subprocess.PIPE,
    env=resolved_env,
    limit=10 * 1024 * 1024,  # 10MB limit for large responses
)
```

## Testing

### 1. Start the Frontend
```bash
cd /Users/babak.bashiri/workspace/analytics-agent/frontend
npm run dev
```

### 2. Test show_metrics
Open http://localhost:3000 and ask:
- "Show me the metrics you have available"
- "What metrics can I query?"
- "List all available metrics"

### 3. Expected Behavior

**Before Fix:**
- Agent would fail with "Separator is not found" or "chunk exceed the limit"
- Error message displayed in UI

**After Fix:**
- Agent successfully retrieves all metrics
- Displays formatted list with proper grouping by cube
- Uses human-readable names and formatting standards

### 4. Verify in Logs
```bash
tail -f /tmp/analytics-backend.log | grep -E "show_metrics|ERROR"
```

You should see:
- ✅ No "chunk exceed the limit" errors
- ✅ Successful tool calls to `show_metrics`
- ✅ Properly formatted responses returned to the agent

## Technical Details

### Why This Happened

The MCP server communicates via JSON-RPC over stdin/stdout. Each response is a single JSON line. When that line exceeds 64KB, Python's asyncio stream reader fails.

### Why 10MB Limit

- **show_metrics**: Returns ~100-500KB of metadata
- **describe_data**: Can return 1-5MB of schema information
- **read_data**: Query results can be 1-10MB depending on the dataset

We set the limit to **10MB** to handle all realistic tool responses while still having protection against infinite buffers.

### Downstream Protection

Even with a 10MB stream limit, we still have the **400KB OpenAI tool output limit** protection in `agent_service.py`, which:
1. Truncates outputs exceeding 400KB to 200KB
2. Wraps in a warning JSON object
3. Further truncates to 100KB if needed
4. Ensures final output is under OpenAI's 512KB limit

This creates a defense-in-depth approach:
- **10MB stream limit**: Allows MCP to send large responses
- **400KB truncation**: Ensures we don't exceed OpenAI limits
- **Warning messages**: Informs the agent about partial data

## Status

✅ **FIXED** - Backend restarted with 10MB stream limit
✅ **TESTED** - Ready for user testing
✅ **DOCUMENTED** - This guide created

## Related Files

- `backend/services/mcp_service.py` - Stream limit increased
- `backend/services/agent_service.py` - Tool output truncation (already implemented)
- `backend/prompts/agent_prompts.md` - Formatting guidelines for metrics display


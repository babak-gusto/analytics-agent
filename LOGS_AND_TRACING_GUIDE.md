# 📊 Logs & Tracing - Quick Reference

## Log Files Location

### Current Session
```bash
# Backend application log
/tmp/analytics-backend-labels.log

# Chat interaction log (persistent)
/Users/babak.bashiri/workspace/analytics-agent/backend/chat_logs.jsonl
```

### Previous Sessions
```bash
# All backend logs
/tmp/analytics-backend-*.log

# Total: 16 files, ~417KB
```

---

## Real-Time Monitoring

### Watch Everything
```bash
tail -f /tmp/analytics-backend-labels.log
```

### Watch Specific Events

**Traces:**
```bash
tail -f /tmp/analytics-backend-labels.log | grep TRACE
```

**Errors:**
```bash
tail -f /tmp/analytics-backend-labels.log | grep ERROR
```

**Agent Initialization:**
```bash
tail -f /tmp/analytics-backend-labels.log | grep "Loaded Gusto\|initialized"
```

**Tool Calls:**
```bash
tail -f /tmp/analytics-backend-labels.log | grep "Tool\|function"
```

**New Sessions:**
```bash
tail -f /Users/babak.bashiri/workspace/analytics-agent/backend/chat_logs.jsonl | jq '.'
```

---

## Chat History Analysis

### View Recent Conversations
```bash
# Last 10 interactions (formatted)
tail -10 /Users/babak.bashiri/workspace/analytics-agent/backend/chat_logs.jsonl | jq '.'

# Last 5 user questions
tail -5 /Users/babak.bashiri/workspace/analytics-agent/backend/chat_logs.jsonl | jq -r '.user_prompt'

# Last 5 AI responses
tail -5 /Users/babak.bashiri/workspace/analytics-agent/backend/chat_logs.jsonl | jq -r '.ai_response'
```

### Search & Filter
```bash
# Find specific session
grep "session_abc123" chat_logs.jsonl | jq '.'

# Count total interactions
wc -l chat_logs.jsonl

# Search for keyword in questions
jq -r 'select(.user_prompt | contains("ARR")) | .user_prompt' chat_logs.jsonl
```

---

## Tracing

### Trace Structure

```
📦 Trace: "Analytics Agent Chat"
  ├── trace_id: Unique identifier
  ├── group_id: Session ID (links conversation)
  ├── duration_ms: Total time
  └── spans: Array of operations
      ├── 🤖 Agent Span: "Assistant: Analytics Assistant"
      │   ├── Input: thread_id, run_id
      │   ├── Output: response_length, token_usage
      │   └── Duration: Time taken
      ├── 🔧 Function Span: "describe_data"
      │   ├── Input: Tool arguments
      │   ├── Output: Result data
      │   └── Duration: Tool execution time
      └── 🔧 Function Span: "read_data"
          ├── Input: Query parameters
          ├── Output: Data result
          └── Duration: Query time
```

### View Traces

**Summary (INFO level):**
```bash
# Current session
grep TRACE_EXPORT /tmp/analytics-backend-labels.log

# Previous sessions
grep TRACE_EXPORT /tmp/analytics-backend-tracing.log | tail -10
```

**Example output:**
```
TRACE_EXPORT: Analytics Agent Chat | Duration: 83198.79ms | 
              Spans: 3 | Status: success | ID: trace_fa6b...
```

### Enable Detailed Tracing

To see full span data (inputs, outputs, metadata):

```bash
# 1. Set DEBUG level
export LOG_LEVEL=DEBUG

# 2. Restart backend
pkill -f "uvicorn.*main:app"
cd /Users/babak.bashiri/workspace/analytics-agent/backend
uv run uvicorn main:app --reload --port 8000 > /tmp/debug.log 2>&1 &

# 3. Watch detailed traces
tail -f /tmp/debug.log | grep TRACE_DATA
```

---

## Log Data Examples

### Chat Log Entry (JSONL)

```json
{
  "chat_id": "session_20251016_7ea9aec2",
  "user_prompt": "What's our current ARR?",
  "ai_response": "Current ARR is $145.3M, up 28% YoY...",
  "timestamp": "2025-10-16T10:21:04.323970",
  "metadata": {
    "run_id": "run_LiKAcGUyQd1HemZIlxvWSbsk",
    "usage": {
      "completion_tokens": 368,
      "prompt_tokens": 293473,
      "total_tokens": 293841
    }
  }
}
```

### Trace Export Entry

```
2025-10-16 09:57:16 - TRACE_EXPORT: Analytics Agent Chat | 
    Duration: 83198.79ms | Spans: 3 | Status: success | 
    ID: trace_fa6bfb5053db4964aad0ac61bf782843
```

### Backend Log Entry

```
2025-10-16 10:20:30 - services.agent_service - INFO - 
    Loaded Gusto language guide (20123 chars, ~20KB)
```

---

## Common Tasks

### Debugging

**Check if backend is running:**
```bash
ps aux | grep uvicorn | grep -v grep
```

**View startup errors:**
```bash
head -50 /tmp/analytics-backend-labels.log
```

**Check last error:**
```bash
grep ERROR /tmp/analytics-backend-labels.log | tail -1
```

### Performance Analysis

**Token usage per conversation:**
```bash
jq '.metadata.usage.total_tokens' chat_logs.jsonl | tail -20
```

**Average tokens per interaction:**
```bash
jq '.metadata.usage.total_tokens' chat_logs.jsonl | \
    awk '{sum+=$1; count++} END {print sum/count}'
```

**Trace durations:**
```bash
grep TRACE_EXPORT /tmp/analytics-backend-labels.log | \
    sed 's/.*Duration: \([0-9.]*\)ms.*/\1/' | \
    awk '{sum+=$1; count++} END {print "Avg:", sum/count, "ms"}'
```

### Audit & Compliance

**Export all interactions for specific date:**
```bash
grep "2025-10-16" chat_logs.jsonl > interactions_oct16.jsonl
```

**Extract just the questions:**
```bash
jq -r '.user_prompt' chat_logs.jsonl > all_questions.txt
```

**Count interactions by session:**
```bash
jq -r '.chat_id' chat_logs.jsonl | sort | uniq -c
```

---

## Log Rotation

### Current Logs (in /tmp)
- Persist until system reboot
- Development logs accumulate
- Safe to delete old logs:
  ```bash
  rm /tmp/analytics-backend-*.log
  ```

### Chat Logs (persistent)
- Stored in `backend/chat_logs.jsonl`
- Appends to file (grows over time)
- Rotate manually:
  ```bash
  mv chat_logs.jsonl chat_logs_$(date +%Y%m%d).jsonl
  touch chat_logs.jsonl
  ```

---

## Troubleshooting

### No traces appearing?
- Traces are created on user interactions
- Check: `grep TRACE /tmp/analytics-backend-labels.log`
- If empty: Try asking a question in the UI

### Chat logs empty?
- Logs are created after first conversation
- Check: `ls -lh chat_logs.jsonl`
- If not found: Start a chat session

### Want more detail?
- Set `LOG_LEVEL=DEBUG` in `.env`
- Restart backend
- Watch for `TRACE_DATA` entries

---

## Quick Status Check

```bash
# One-liner to check everything
echo "Backend: $(ps aux | grep uvicorn | grep -v grep | wc -l) process(es)"
echo "Log size: $(du -h /tmp/analytics-backend-labels.log 2>/dev/null || echo '0')"
echo "Total chats: $(wc -l < /Users/babak.bashiri/workspace/analytics-agent/backend/chat_logs.jsonl 2>/dev/null || echo '0')"
echo "Last activity: $(tail -1 /tmp/analytics-backend-labels.log | awk '{print $1, $2}')"
```

---

## Current Status

✅ **Backend:** Running (PID: 59909)  
✅ **Logging:** Active at INFO level  
✅ **Tracing:** Enabled (embedded in logs)  
✅ **Chat logs:** Recording to `chat_logs.jsonl`  
📊 **Total interactions:** 82

---

## Additional Resources

- **Tracing Implementation:** See `TRACING_IMPLEMENTATION.md`
- **Architecture:** See `README_V2.md`
- **Troubleshooting:** See `TROUBLESHOOTING.md`

---

**All logs and traces are accessible and ready for monitoring, debugging, and analysis!** 📊✨





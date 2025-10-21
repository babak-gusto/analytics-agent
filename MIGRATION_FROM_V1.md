# Migration Guide: v1 → v2

**From**: analytics-agent (FastAPI + OpenAI Function Calling)  
**To**: analytics-agent-v2 (OpenAI Agents SDK)

---

## Overview

This guide helps you understand what's changing and how to migrate from v1 to v2.

**TL;DR**: v2 uses OpenAI Agents SDK for better orchestration but maintains the same MCP-agnostic architecture and user experience.

---

## What's Staying the Same ✅

### Architecture Principles
- **MCP-Agnostic**: Agent still has zero knowledge of Cube.js, DataHub, etc.
- **Config-Driven**: Still use JSON files for LLM and MCP configuration
- **Dynamic Tool Discovery**: Agent still discovers tools from MCP servers at runtime
- **Generic Design**: No hardcoded data source logic

### User Experience
- **Web Chat Interface**: Same Next.js frontend (with minor updates)
- **Real-Time Streaming**: Still shows progress as agent works
- **Tool Trace Visualization**: Still displays tool calls and parameters
- **Markdown Rendering**: Still formats responses beautifully
- **Token Usage Indicator**: Still shows context usage

### Key Features
- **Multi-Turn Conversations**: Still maintains context across questions
- **Schema Summarization**: Still uses 85K → 10K token reduction
- **Session Management**: Still generates unique session IDs
- **Audit Logging**: Still logs to `chat_logs.jsonl`

---

## What's Changing 🔄

### 1. Agent Orchestration

**v1 (Manual Loop)**:
```python
# main.py
max_iterations = 10
iteration = 0

while iteration < max_iterations:
    iteration += 1
    
    # Call LLM
    response = llm.create_chat_completion(
        messages=conversation_messages,
        tools=llm_functions,
    )
    
    # Check for tool calls
    if not response.choices[0].message.tool_calls:
        # Done, return response
        break
    
    # Execute tools manually
    for tool_call in response.choices[0].message.tool_calls:
        result = await execute_tool(tool_call)
        conversation_messages.append(result)
```

**v2 (SDK Runner)**:
```python
# main.py
from agents import Agent, Session, Runner

# Create agent once
agent = await agent_factory.create_agent(session_id)

# Run agent (SDK handles loop, retries, etc.)
result = await Runner.run(
    agent=agent,
    input_data={"message": user_query},
    session=session,
)
```

**Benefit**: Less code, automatic retries, better error handling.

---

### 2. Conversation History

**v1 (Manual Tracking)**:
```python
# Frontend sends full conversation history back
conversation_messages = request.messages  # All messages from UI

# Backend manually trims context
def manage_context_window(messages: list, max_exchanges: int = 2) -> list:
    # Custom logic to dedupe, trim, summarize
    ...
```

**v2 (SDK Session)**:
```python
# Create session once
session = Session()

# SDK automatically tracks conversation
result = await Runner.run(
    agent=agent,
    input_data={"message": user_query},
    session=session,  # SDK manages history
)

# Session persists across requests
sessions[session_id] = session
```

**Benefit**: Automatic history management, less state to track.

---

### 3. Tool Execution

**v1 (Manual)**:
```python
# Execute each tool manually
for tool_call in message.tool_calls:
    tool_name = tool_call.function.name
    tool_args = json.loads(tool_call.function.arguments)
    
    # Call MCP
    try:
        result = await mcp_service.call_tool(tool_name, tool_args)
        conversation_messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": json.dumps(result),
        })
    except Exception as e:
        # Manual error handling
        ...
```

**v2 (SDK Tools)**:
```python
# Define tool once
async def read_data_tool(**kwargs) -> str:
    result = await mcp_service.call_tool("read_data", kwargs)
    return json.dumps(result)

# Register with agent
agent = Agent(
    name="Analytics Agent",
    instructions="...",
    tools=[read_data_tool, describe_data_tool, ...],
)

# SDK handles execution, retries, errors automatically
result = await Runner.run(agent, input_data, session)
```

**Benefit**: SDK handles retries, errors, and execution flow.

---

### 4. Streaming

**v1 (Custom SSE)**:
```python
# Custom event generator
async def event_generator():
    # Manually emit events
    yield f"event: tool_call\n"
    yield f"data: {json.dumps({...})}\n\n"
    
    # Manually track state
    tool_trace = []
    # ...
```

**v2 (SDK + SSE)**:
```python
# SDK provides structured results
result = await Runner.run(agent, input_data, session, stream=True)

# Convert to SSE for frontend
async def event_generator():
    # SDK streams results (if supported)
    async for event in result.stream():
        yield f"event: {event.type}\n"
        yield f"data: {json.dumps(event.data)}\n\n"
```

**Note**: Exact streaming implementation depends on SDK capabilities.

---

### 5. Error Handling

**v1 (Manual try/catch everywhere)**:
```python
try:
    result = await mcp_service.call_tool(...)
except Exception as e:
    # Manual handling
    logger.error(...)
    yield error_event(...)
```

**v2 (SDK + Guardrails)**:
```python
# SDK handles most errors internally
# Add custom guardrails for special cases

from agents import InputGuardrail, OutputGuardrail

class TokenLimitGuardrail(InputGuardrail):
    async def validate(self, input_data):
        # Check token limit before processing
        if estimate_tokens(input_data) > 100000:
            raise Exception("Input too large")

agent = Agent(
    name="Analytics Agent",
    instructions="...",
    tools=[...],
    input_guardrails=[TokenLimitGuardrail()],
)
```

**Benefit**: Centralized error handling, less boilerplate.

---

## Migration Steps

### Step 1: Set Up New Project

```bash
# Create new directory
mkdir analytics-agent-v2
cd analytics-agent-v2

# Copy configuration files from v1
cp ../analytics-agent/backend/config/llm_config.json backend/config/
cp ../analytics-agent/backend/config/mcp_config.json backend/config/
cp ../analytics-agent/backend/.env backend/

# Copy prompts
cp ../analytics-agent/backend/agent_prompts.md backend/prompts/
```

---

### Step 2: Implement MCP Service

**Good news**: MCP service can be mostly copied from v1!

```bash
# Copy MCP service (it's already generic)
cp ../analytics-agent/backend/services/mcp_service.py backend/services/

# Minor updates needed:
# - Remove llm_service import
# - Ensure async/await consistency
```

**Changes Required**:
- None! Your v1 MCP service is already generic and reusable.

---

### Step 3: Create Agent Factory

**New file**: `backend/agent.py`

```python
# agent.py
from agents import Agent
from services.mcp_service import MCPService

class AnalyticsAgentFactory:
    def __init__(self, mcp_service: MCPService):
        self.mcp_service = mcp_service
    
    async def create_agent(self, session_id: str) -> Agent:
        # Load prompts (reuse v1 logic)
        base_instructions = load_base_prompts()
        mcp_instructions = await load_mcp_prompts()
        
        # Convert MCP tools (reuse v1 discovery)
        mcp_tools = await self.mcp_service.list_tools()
        agent_tools = convert_to_agent_tools(mcp_tools)
        
        # Create agent
        return Agent(
            name="Analytics Agent",
            instructions=f"{base_instructions}\n\n{mcp_instructions}",
            tools=agent_tools,
        )
```

---

### Step 4: Update FastAPI Backend

**Changes needed** in `main.py`:

**Before (v1)**:
```python
@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    async def event_generator():
        # Manual agent loop
        while iteration < max_iterations:
            response = llm.create_chat_completion(...)
            if not response.tool_calls:
                break
            # Execute tools...
```

**After (v2)**:
```python
@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    async def event_generator():
        # Get or create session
        session_id = request.session_id or generate_session_id()
        session = sessions.get(session_id, Session())
        
        # Create agent
        agent = await agent_factory.create_agent(session_id)
        
        # Run agent (SDK handles everything)
        result = await Runner.run(agent, input_data, session)
        
        # Stream results
        yield format_sse(result)
```

**Lines of Code**:
- v1: ~960 lines in main.py
- v2: ~400 lines in main.py (estimated)

---

### Step 5: Update Frontend (Minor Changes)

**Good news**: Frontend is 95% the same!

**Changes needed**:
1. Handle new event types from backend
2. Update session ID handling
3. Minor type updates

**Example** (`frontend/app/page.tsx`):
```typescript
// v1
const [messages, setMessages] = useState([]);
const [fullContext, setFullContext] = useState([]);  // Manual tracking

// v2
const [messages, setMessages] = useState([]);
const [sessionId, setSessionId] = useState(null);  // SDK handles context
```

---

### Step 6: Test & Validate

```bash
# 1. Test MCP connection
curl http://localhost:8000/api/mcp/tools

# 2. Test simple query
curl -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "What data is available?"}'

# 3. Test multi-turn conversation
# Start chat, ask follow-up with session_id

# 4. Verify context management
# Ask 3-5 questions, check no context_length_exceeded

# 5. Compare v1 vs v2 results
# Same question → same answer?
```

---

## What to Migrate

### Must Migrate

1. **Agent orchestration** - Replace manual loop with `Runner.run()`
2. **Conversation history** - Use SDK `Session`
3. **Tool execution** - Convert to SDK tools
4. **Main backend logic** - Simplify with SDK primitives

### Can Copy As-Is

1. **MCP Service** - Already generic ✅
2. **Configuration files** - Same format ✅
3. **Frontend** - Minor updates only ✅
4. **Prompts** - Same files ✅
5. **Environment variables** - Same ✅

### Should Refactor

1. **Context management** - Simplify with SDK Session
2. **Error handling** - Use SDK guardrails
3. **Streaming logic** - Leverage SDK streaming
4. **Session tracking** - Use SDK Session ID

---

## Feature Parity Checklist

**Core Features**:
- [ ] Natural language queries work
- [ ] Multi-turn conversations maintain context
- [ ] Tool trace shows execution steps
- [ ] Token usage indicator updates
- [ ] Session IDs are unique
- [ ] Audit logs are written
- [ ] Schema summarization reduces tokens
- [ ] Context limit errors don't occur

**Data Integrity**:
- [ ] Same question → same answer (v1 vs v2)
- [ ] SQL queries are correct
- [ ] Results match expected values
- [ ] No hallucinations or assumptions

**Performance**:
- [ ] Response time ≤ v1 response time
- [ ] Token usage ≤ v1 token usage
- [ ] No crashes or timeouts

---

## Testing Strategy

### Unit Tests

```bash
# Test MCP service (should pass with v1 code)
pytest tests/test_mcp_service.py

# Test agent factory (new)
pytest tests/test_agent.py

# Test main endpoint (refactored)
pytest tests/test_main.py
```

### Integration Tests

```bash
# End-to-end conversation
pytest tests/test_e2e_conversation.py

# Context management
pytest tests/test_context_management.py

# MCP integration
pytest tests/test_mcp_integration.py
```

### Comparison Tests

```python
# tests/test_v1_vs_v2.py
@pytest.mark.parametrize("question", [
    "What is ARR in June 2025?",
    "Show monthly revenue trend",
    "Compare Q1 vs Q2",
])
async def test_v1_v2_equivalence(question):
    """Verify v2 produces same results as v1"""
    
    # Call v1
    v1_response = await v1_agent.ask(question)
    
    # Call v2
    v2_response = await v2_agent.ask(question)
    
    # Compare
    assert v1_response["data"] == v2_response["data"]
    assert v1_response["sql"] == v2_response["sql"]
```

---

## Rollback Plan

**If v2 has issues**, you can easily roll back:

```bash
# Switch backend to v1
cd ../analytics-agent/backend
uvicorn main:app --reload --port 8000

# Frontend already compatible (minor changes)
# Or use v1 frontend
cd ../analytics-agent/frontend
npm run dev
```

**Recommendation**: Run v1 and v2 in parallel initially:
- v1 on port 8000 (production)
- v2 on port 8001 (testing)

Then gradually shift traffic to v2.

---

## Timeline

| Phase | Duration | Tasks |
|-------|----------|-------|
| **Setup** | 1 day | Project structure, copy configs |
| **Core Agent** | 1 week | MCP service, agent factory, SDK integration |
| **Backend API** | 1 week | FastAPI endpoints, streaming, sessions |
| **Frontend** | 3 days | Update event handling, test UI |
| **Testing** | 1 week | Unit tests, integration tests, v1 vs v2 comparison |
| **Validation** | 3 days | Performance testing, user acceptance |
| **Deployment** | 2 days | Docker, k8s, production rollout |

**Total**: ~4 weeks

---

## Key Decisions

### 1. When to Migrate?

**Migrate if**:
- ✅ You want better maintainability
- ✅ You're experiencing agent loop bugs
- ✅ You want built-in observability
- ✅ You have time for refactoring

**Stay on v1 if**:
- ✅ v1 is working well for you
- ✅ You need absolute control over execution
- ✅ You're resource-constrained
- ✅ SDK is too new/unstable

### 2. Big Bang vs Gradual?

**Recommended: Gradual**
1. Build v2 in parallel
2. Test thoroughly
3. Run both side-by-side
4. Shift traffic gradually
5. Monitor for issues

**Not Recommended: Big Bang**
- Too risky
- Hard to debug issues
- No rollback plan

### 3. What to Optimize?

**Priority 1** (Must work):
- Core query functionality
- Context management
- MCP integration

**Priority 2** (Should work):
- Streaming UX
- Error handling
- Performance

**Priority 3** (Nice to have):
- Advanced features
- Optimizations
- Polish

---

## Common Issues

### Issue: SDK Session doesn't preserve history

**Symptom**: Follow-up questions don't have context

**Fix**:
```python
# Store session by ID
sessions[session_id] = session

# Reuse on next request
session = sessions.get(session_id, Session())
```

---

### Issue: Tools not discovered

**Symptom**: Agent says "I don't have access to that tool"

**Fix**:
```python
# Ensure MCP service initialized before agent creation
await mcp_service.initialize()

# Then create agent
agent = await agent_factory.create_agent(session_id)
```

---

### Issue: Context limit still exceeded

**Symptom**: context_length_exceeded error on turn 3+

**Fix**:
```python
# Ensure schema summarization is applied
# Check SDK session is trimming properly
# May need custom context manager on top of SDK
```

---

## Resources

- [OpenAI Agents SDK Docs](https://platform.openai.com/docs/agents)
- [v1 Implementation](../analytics-agent)
- [PRD](./PRD.md)
- [Technical Specs](./TECHNICAL_SPECS.md)

---

## Questions?

**Q: Do I have to migrate?**  
A: No! v1 is fully functional. Migrate when you're ready for better maintainability.

**Q: Can I migrate gradually?**  
A: Yes! Run both in parallel and shift traffic slowly.

**Q: What if SDK doesn't support something I need?**  
A: You can extend SDK behavior or fall back to v1 approach for that feature.

**Q: Will my MCP servers need changes?**  
A: No! They're already generic and work with both v1 and v2.

---

**Good luck with your migration!** 🚀

The v2 implementation should be cleaner, more maintainable, and more robust than v1, while preserving all the hard-learned lessons about MCP-agnostic design, context management, and user experience.


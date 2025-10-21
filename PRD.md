# Analytics Agent v2 - Product Requirements Document

**Project Name**: Analytics Agent v2 (OpenAI Agents SDK Implementation)  
**Version**: 2.0.0  
**Date**: October 2025  
**Status**: Planning  
**Previous Version**: analytics-agent (FastAPI + OpenAI Function Calling)

---

## Executive Summary

Build a self-service analytics AI agent that enables users to query data through natural language using a web-based chat interface. The agent uses the Model Context Protocol (MCP) to connect to various data sources (Cube.js, DataHub, Snowflake, etc.) and leverages the OpenAI Agents SDK for robust agent orchestration, conversation management, and tool execution.

**Key Differentiators from v1:**
- Use OpenAI Agents SDK for better agent orchestration and built-in session management
- Leverage SDK's native handoffs, guardrails, and tracing
- Maintain MCP-agnostic architecture (no hardcoded data source logic)
- Improved streaming and real-time visibility
- Built-in observability through SDK tracing

---

## Table of Contents

1. [Business Goals](#business-goals)
2. [User Stories](#user-stories)
3. [Functional Requirements](#functional-requirements)
4. [Technical Requirements](#technical-requirements)
5. [Architecture](#architecture)
6. [MCP Integration](#mcp-integration)
7. [UI/UX Requirements](#uiux-requirements)
8. [Security & Compliance](#security--compliance)
9. [Performance Requirements](#performance-requirements)
10. [Success Metrics](#success-metrics)
11. [Out of Scope](#out-of-scope)
12. [Migration from v1](#migration-from-v1)

---

## Business Goals

### Primary Goals
1. **Democratize data access** - Enable non-technical users to query complex data sources using natural language
2. **Accelerate insights** - Reduce time from question to answer from hours/days to seconds
3. **Reduce BI team workload** - Offload repetitive queries to AI agent
4. **Ensure data accuracy** - Use MCP servers to guarantee queries use correct schemas and business logic

### Success Criteria
- Users can ask data questions and get accurate answers within 10 seconds
- 80% of queries succeed without human intervention
- Agent maintains context across 3+ conversation turns
- All queries are logged for audit/compliance
- Agent works with multiple data sources without code changes

---

## User Stories

### Primary Users: Business Analysts, Product Managers, Executives

**As a business analyst, I want to:**
- Ask "What was revenue in Q3 2025?" and get an accurate answer with SQL shown
- Follow up with "Compare to Q2" without repeating context
- See monthly trends visualized in charts
- Understand what data sources are available
- Trust that the agent is using the correct business definitions (e.g., net vs gross revenue)

**As a data team member, I want to:**
- Connect new data sources (MCP servers) without changing agent code
- Control what data the agent can access through MCP server configuration
- Audit all queries made by the agent
- See token usage to manage costs
- Customize agent behavior through prompts (not code)

**As a system administrator, I want to:**
- Track sessions for compliance and debugging
- Set guardrails on what queries are allowed
- Monitor agent performance and errors
- Control which users have access to which data sources

---

## Functional Requirements

### F1: Natural Language Query Processing

**Description**: Users ask data questions in natural language, agent translates to queries and returns results.

**Requirements**:
1. Agent accepts text input from chat interface
2. Agent understands context from previous messages in conversation
3. Agent can handle follow-up questions (e.g., "What about last year?")
4. Agent shows its reasoning and planning (not a black box)
5. Agent returns structured answers with supporting data

**Acceptance Criteria**:
- ✅ User asks "What is ARR in June 2025?" → Gets numeric answer + SQL
- ✅ User follows up "Show monthly trend" → Agent remembers ARR context
- ✅ User asks ambiguous question → Agent asks clarifying questions
- ✅ User makes typo → Agent understands intent and proceeds

---

### F2: MCP Integration (Generic, Not Hardcoded)

**Description**: Agent connects to any MCP server without knowing specific details about the data source.

**Requirements**:
1. Agent discovers available tools from MCP server dynamically
2. Agent reads tool descriptions to understand what each tool does
3. Agent reads MCP prompts to understand data source conventions
4. Agent has **zero hardcoded knowledge** of Cube.js, DataHub, or any specific MCP server
5. Agent works with stdio and HTTP MCP transports

**Critical Architecture Principle**:
> The agent should not know about "cubes", "measures", "dimensions", or any Cube.js concepts. It should work equally well with a DataHub MCP server, Snowflake MCP server, or any future MCP server. All data-source-specific logic lives in the MCP server, not the agent.

**Acceptance Criteria**:
- ✅ Connect Cube MCP server → Agent can query Cube data
- ✅ Swap Cube for DataHub MCP server → Agent can query DataHub without code changes
- ✅ MCP server adds new tool → Agent discovers and uses it automatically
- ✅ No grep for "cube", "measure", "dimension" in agent code (except in comments/docs)

---

### F3: Multi-Turn Conversations

**Description**: Agent maintains context across multiple questions in a conversation.

**Requirements**:
1. Agent remembers full conversation history (user questions, tool calls, responses)
2. Agent preserves conversation context across follow-up questions
3. Agent doesn't re-fetch schema on every question (context management)
4. Agent handles context window limits gracefully (summarization/trimming)
5. Session IDs are unique per conversation and consistent within conversation

**Context Management Strategy** (learned from v1):
- First turn: Load full schema from MCP server (may be large, e.g., 85K tokens)
- Subsequent turns: Use summarized schema (10-12K tokens)
- Keep last 2 user exchanges in context (with complete tool calls/responses)
- Deduplicate system prompts to avoid accumulation
- Trim at user message boundaries to avoid orphaned tool responses

**Acceptance Criteria**:
- ✅ Turn 1: "What is ARR?" → Agent loads schema, answers
- ✅ Turn 2: "Show monthly trend" → Agent uses cached schema, remembers ARR context
- ✅ Turn 3-5: Continued questions work without context_length_exceeded errors
- ✅ Token usage stable at ~40-60% of context window after turn 2

---

### F4: Real-Time Streaming & Visibility

**Description**: Users see the agent's progress in real-time as it works.

**Requirements**:
1. Streaming responses using Server-Sent Events (SSE)
2. Show tool discovery phase with server names and tool counts
3. Show when agent is calling tools (tool name, parameters)
4. Show tool responses (formatted, not raw JSON)
5. Show final response with streaming text
6. Show token usage indicator in UI

**UI States**:
- 🔄 Loading: "Discovering tools..."
- 🔧 Tool Call: "Calling describe_data..."
- 📊 Tool Response: "Loaded schema with 52 cubes"
- 🤔 Planning: "LLM planning next step..."
- ✅ Complete: Final answer with markdown formatting

**Acceptance Criteria**:
- ✅ User sees each tool call as it happens
- ✅ User can expand to see tool parameters and responses
- ✅ Tool responses are formatted (tables for data, JSON for metadata)
- ✅ Token usage updates after each LLM call
- ✅ No duplicate tool calls in UI

---

### F5: Session Management & Audit Logging

**Description**: Every conversation has a unique session ID, all interactions are logged.

**Requirements**:
1. Generate unique session ID per conversation (format: `session_YYYYMMDD_<8_hex>`)
2. Preserve session ID across follow-up questions in same conversation
3. Log every user prompt and AI response to `chat_logs.jsonl`
4. Include session ID, timestamp, and full content in logs
5. MCP servers should receive session ID if they need it

**Logging Format**:
```json
{
  "chat_id": "session_20251015_a3f8c2d1",
  "user_prompt": "What is ARR in June 2025?",
  "ai_response": "The ARR for June 2025 is $855M...",
  "timestamp": "2025-10-15T10:30:45.123456"
}
```

**Acceptance Criteria**:
- ✅ Each new conversation gets unique session ID
- ✅ Follow-up questions in same conversation use same session ID
- ✅ No more hardcoded "abc123" in logs
- ✅ Logs can be used for compliance audits

---

### F6: Schema Summarization (Token Optimization)

**Description**: Reduce large schemas from 85K → 10-12K tokens for efficient context usage.

**Requirements**:
1. First question: Use full schema from MCP server
2. Follow-up questions: Use summarized schema
3. Summary preserves critical information:
   - All cube/table names
   - First 5 measures/fields per cube (with types!)
   - First 5 dimensions/columns per cube (with types!)
   - Type guidance for LLM (string vs time vs number)
4. **CRITICAL**: Schema summarization logic should move to MCP server in future
   - Agent's current implementation is a temporary workaround
   - MCP server should support `describe_data(format="summary")`
   - Agent should just pass through what MCP returns

**Type Information** (essential for correct queries):
```markdown
**Dimensions**: revenue_year_month (string), revenue_date (time), 
                 revenue_amount (number)
```

Without types, LLM will:
- Try to use strings in timeDimensions → Snowflake error
- Confuse which fields are aggregatable
- Generate invalid queries

**Acceptance Criteria**:
- ✅ Turn 1: 85K tokens used for schema
- ✅ Turn 2+: 10-12K tokens used for schema
- ✅ LLM generates correct queries with summarized schema
- ✅ No type-related query errors (e.g., "Timestamp '2024-04' not recognized")

---

### F7: Error Handling & Recovery

**Description**: Agent handles errors gracefully and attempts recovery.

**Requirements**:
1. Tool call fails → Agent sees error message and can retry with fixes
2. Context limit exceeded → Agent summarizes or drops old context
3. MCP server unavailable → Agent shows clear error to user
4. Invalid query → Agent learns from SQL error and fixes query
5. No infinite retry loops (max 2 retries per tool)

**Example Error Recovery**:
```
User: "Show revenue trend"
Agent: Calls read_data with revenue_year_month in timeDimensions
MCP: Error: "Timestamp '2024-04' not recognized"
Agent: Realizes revenue_year_month is string, not time
Agent: Retries with revenue_date in timeDimensions instead
Success!
```

**Acceptance Criteria**:
- ✅ Query error → Agent retries with fix (up to 2 times)
- ✅ MCP connection error → Clear error message to user
- ✅ Context limit → Agent trims context and continues
- ✅ No crashes or unhandled exceptions

---

## Technical Requirements

### T1: Technology Stack

**Backend**:
- **Framework**: OpenAI Agents SDK (Python)
- **Web Framework**: FastAPI (for HTTP endpoints, SSE)
- **Python**: ≥3.10 with type hints
- **MCP Client**: Support stdio and HTTP transports
- **LLM**: OpenAI (configurable, support other providers in future)
- **Dependency Management**: uv

**Frontend**:
- **Framework**: Next.js 15 (React)
- **Language**: TypeScript
- **UI Libraries**: Tailwind CSS
- **Markdown**: react-markdown, remark-gfm, rehype-highlight
- **HTTP Client**: fetch (native)
- **Package Manager**: npm

**Infrastructure**:
- **Development**: Local (macOS/Linux)
- **Deployment**: Docker + Kubernetes (Helm charts)
- **Observability**: OpenAI Agents SDK tracing + standard logging

---

### T2: Configuration Management

**All configuration must be externalized in config files, not hardcoded.**

**`llm_config.json`**:
```json
{
  "provider": "openai",
  "model": "gpt-4o",
  "temperature": 0.1,
  "api_key_env": "OPENAI_API_KEY"
}
```

**`mcp_config.json`**:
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
    },
    "datahub-staging": {
      "type": "http",
      "url": "http://datahub-mcp.example.com",
      "headers": {
        "Authorization": "Bearer ${DATAHUB_TOKEN}"
      }
    }
  }
}
```

**`agent_prompts.md`**:
- Agent's system prompts
- Should NOT contain MCP-specific instructions
- MCP servers provide their own prompts

---

### T3: OpenAI Agents SDK Primitives Mapping

**Map our current implementation to SDK primitives:**

| Current Implementation | OpenAI Agents SDK Equivalent |
|------------------------|------------------------------|
| Manual conversation history management | `Session` - automatic history |
| OpenAI function calling | `Agent` with `tools` |
| Manual tool execution loop | `Runner.run()` - automatic execution |
| Manual context trimming | SDK handles context windows |
| MCP tool discovery | `tools` parameter on Agent |
| Agent prompts in markdown | `instructions` parameter on Agent |
| MCP server prompts | Inject into `instructions` dynamically |
| Session ID generation | SDK `Session` has built-in ID |
| Custom streaming | SDK has built-in streaming support |

**Key Changes from v1:**
1. Replace manual conversation loop with `Runner.run()`
2. Use `Session` for automatic conversation history
3. Use `InputGuardrail` for request validation
4. Use `OutputGuardrail` for response validation
5. Leverage built-in tracing instead of custom logging
6. Use handoffs if we add specialized sub-agents in future

---

### T4: MCP Integration Architecture

**The agent must remain MCP-agnostic.**

**MCP Service Layer** (`services/mcp_service.py`):
```python
class MCPService:
    """Generic MCP client - no data source knowledge"""
    
    async def list_tools(self) -> list[dict]:
        """Discover tools from all configured MCP servers"""
        
    async def call_tool(self, tool_name: str, args: dict) -> dict:
        """Execute tool on appropriate MCP server"""
        
    async def list_prompts(self) -> list[dict]:
        """Get all prompts from MCP servers"""
        
    async def get_prompt_content(self, prompt_name: str) -> list[dict]:
        """Get specific prompt messages"""
```

**Agent Configuration**:
```python
from agents import Agent

# Load MCP tools dynamically
mcp_tools = await mcp_service.list_tools()
agent_tools = convert_mcp_to_agent_tools(mcp_tools)

# Load MCP prompts dynamically
mcp_prompts = await mcp_service.list_prompts()
prompt_instructions = "\n\n".join(mcp_prompts)

# Create agent with dynamic configuration
analytics_agent = Agent(
    name="Analytics Agent",
    instructions=f"""
    {agent_base_prompts}
    
    {prompt_instructions}
    
    Session ID: {session_id}
    """,
    tools=agent_tools,
)
```

**No Hardcoded Logic**:
```python
# ❌ BAD - Hardcoded Cube logic
if "cubes" in schema:
    for cube in schema["cubes"]:
        process_cube(cube)

# ✅ GOOD - Generic logic
schema = await mcp_service.call_tool("describe_data", {})
# Agent doesn't parse schema - just passes to LLM
```

---

### T5: Context Window Management

**Problem**: Large schemas (85K tokens) + conversation = context limit exceeded.

**Solution** (multi-layered):

**Layer 1: Schema Summarization**
- Turn 1: Full schema (85K tokens)
- Turn 2+: Summarized schema (10-12K tokens)
- **Future**: MCP server provides summary via `format` parameter

**Layer 2: Conversation Trimming**
- Keep last 2 complete user exchanges
- Deduplicate system prompts
- Trim at user message boundaries (avoid orphaning tool responses)

**Layer 3: OpenAI Prompt Caching**
- System prompts automatically cached (>1024 tokens)
- Cached tokens don't count toward API rate limits (billing only)
- Schema is cached after first use

**Token Budget**:
```
128K total (gpt-4o)
- 5K system prompts (cached after first turn)
- 10K schema summary (cached after first turn) 
- 113K conversation (allows 2-3 exchanges)
= ~40-60% sustained usage
```

**Implementation in SDK**:
```python
from agents import Session

# SDK automatically manages conversation history
session = Session()

# On continuation, SDK prunes old messages automatically
# We just need to ensure schema summarization
```

---

### T6: Streaming & Real-Time Updates

**Requirements**:
1. Backend streams events to frontend via SSE
2. Frontend updates UI in real-time
3. Show progress at each step
4. Allow cancellation (future)

**Event Types**:
```typescript
type StreamEvent = 
  | { event: "tool_discovery", data: { servers: string[], tool_count: number } }
  | { event: "prompts_loading", data: { prompt_count: number } }
  | { event: "tool_call", data: { tool: string, arguments: object } }
  | { event: "tool_response", data: { tool: string, success: boolean, rows: number } }
  | { event: "planning", data: { stage: string } }
  | { event: "final", data: { summary: string, tool_trace: object[], token_usage: object } }
  | { event: "error", data: { error: string } }
```

**Implementation**:
```python
# FastAPI endpoint
@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    async def event_generator():
        # Tool discovery
        yield f"event: tool_discovery\ndata: {json.dumps(...)}\n\n"
        
        # Run agent with SDK
        result = await Runner.run(agent, input_data, session=session)
        
        # Stream results
        yield f"event: final\ndata: {json.dumps(result)}\n\n"
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")
```

---

## Architecture Principles

### MCP-Agnostic Design (CRITICAL)

**The agent must have ZERO knowledge of:**
- What MCP servers are configured
- What tools MCP servers provide
- Any data source concepts (Cube.js "measures", DataHub "datasets", etc.)
- Specific tool names (`describe_data`, `read_data`, etc.)

**The agent only knows:**
- It is an analytics assistant
- It has access to "tools" (discovered automatically by SDK)
- How to analyze and present data
- The current session ID for logging

### How This Works

```
┌─────────────────────────────────────────────────────────────┐
│ Agent: "I am an analytics assistant"                        │
│                                                              │
│ Instructions:                                                │
│   - Help users analyze data                                 │
│   - Use available tools (WHAT tools? Agent doesn't know!)   │
│   - Present insights clearly                                │
│   - Log with session ID: session_20251015_a3f8c2d1         │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ Uses
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ OpenAI Agents SDK                                            │
│   - Automatically discovers tools from mcp_servers parameter │
│   - Presents tools to LLM as "available functions"          │
│   - Executes tool calls via MCP protocol                    │
│   - Agent never sees MCP implementation details             │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ Discovers from
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ MCP Servers (configured, not hardcoded)                     │
│   - Cube.js MCP: Provides describe_data, read_data, etc.   │
│   - DataHub MCP: Provides search_datasets, get_schema, etc. │
│   - Snowflake MCP: Provides execute_query, list_tables, etc.│
│                                                              │
│ Each server provides:                                        │
│   - Tool definitions (discovered via tools/list)            │
│   - Domain-specific prompts (discovered via prompts/list)   │
└─────────────────────────────────────────────────────────────┘
```

### Benefits of MCP-Agnostic Design

1. **Swap data sources without code changes**
   - Replace Cube.js with DataHub → Just update config
   - Add Snowflake alongside Cube → Just add to config
   - Agent code never changes

2. **Test with mock MCP servers**
   - Create test MCP server with fake tools
   - Agent works identically with test or real servers
   - No code changes between test and production

3. **Easier maintenance**
   - Data source logic lives in MCP servers (where it belongs)
   - Agent code is simple and stable
   - Updates to data sources don't require agent changes

4. **Better separation of concerns**
   - Agent: Analytics logic, presentation, conversation
   - MCP Server: Data access, query generation, business logic
   - Clean interfaces, testable independently

### Anti-Patterns to Avoid

```python
# ❌ BAD - Agent knows about Cube.js concepts
instructions = """
You are an analytics assistant. Use describe_data to get the schema of available cubes.
Then use read_data with measures, dimensions, and timeDimensions to query Cube.js.
"""

# ❌ BAD - Hardcoded tool names
if "revenue" in question:
    schema = await agent.call_tool("describe_data")
    result = await agent.call_tool("read_data", {"measures": ["revenue"]})

# ❌ BAD - Data source specific logic in agent
def format_cube_query(question: str) -> dict:
    return {
        "measures": extract_measures(question),
        "dimensions": extract_dimensions(question),
        "timeDimensions": extract_time_dimensions(question)
    }
```

```python
# ✅ GOOD - Generic analytics instructions
instructions = """
You are an analytics assistant. Use available tools to help users analyze data.
Explore the data structure first, then execute appropriate analyses.
"""

# ✅ GOOD - SDK handles tool execution
result = await Runner.run(
    agent=agent,  # Agent has mcp_servers, SDK discovers tools
    input_data={"message": question},
    session=session,
)

# ✅ GOOD - No data source logic in agent
# Agent receives generic instructions + MCP server prompts
# MCP server prompts explain how to work with that specific data source
```

---

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                           Web Browser                                │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │  Next.js Frontend (TypeScript)                                │  │
│  │  - Chat UI                                                     │  │
│  │  - Markdown rendering                                          │  │
│  │  - Tool trace visualization                                    │  │
│  │  - Token usage indicator                                       │  │
│  └───────────────────────────────────────────────────────────────┘  │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ HTTP + SSE
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    Analytics Agent Backend (Python)                  │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │  OpenAI Agents SDK                                            │  │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐             │  │
│  │  │   Agent    │  │  Session   │  │   Runner   │             │  │
│  │  │ (with      │  │  (history) │  │  (execute) │             │  │
│  │  │  tools)    │  │            │  │            │             │  │
│  │  └────────────┘  └────────────┘  └────────────┘             │  │
│  └───────────────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │  FastAPI (HTTP Server)                                        │  │
│  │  - /api/chat/stream endpoint                                  │  │
│  │  - SSE streaming                                               │  │
│  │  - Session management                                          │  │
│  └───────────────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │  MCP Service Layer (Generic)                                  │  │
│  │  - Tool discovery                                              │  │
│  │  - Tool execution                                              │  │
│  │  - Prompt fetching                                             │  │
│  │  - NO data source specific logic                              │  │
│  └───────────────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │  LLM Service (Configurable)                                   │  │
│  │  - OpenAI client                                               │  │
│  │  - Config-driven (model, temperature)                          │  │
│  └───────────────────────────────────────────────────────────────┘  │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ MCP Protocol (stdio/HTTP)
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         MCP Servers                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │
│  │ Cube.js MCP │  │DataHub MCP  │  │Snowflake MCP│                │
│  │   Server    │  │   Server    │  │   Server    │                │
│  │ (stdio)     │  │   (HTTP)    │  │  (stdio)    │                │
│  │             │  │             │  │             │                │
│  │ - Tools     │  │ - Tools     │  │ - Tools     │                │
│  │ - Prompts   │  │ - Prompts   │  │ - Prompts   │                │
│  │ - Schema    │  │ - Schema    │  │ - Schema    │                │
│  └─────────────┘  └─────────────┘  └─────────────┘                │
│         │                 │                 │                       │
│         └─────────────────┴─────────────────┘                       │
│                           │                                          │
│                           ▼                                          │
│                  ┌─────────────────┐                                │
│                  │   Data Sources  │                                │
│                  │  - Cube.js API  │                                │
│                  │  - DataHub API  │                                │
│                  │  - Snowflake DB │                                │
│                  └─────────────────┘                                │
└─────────────────────────────────────────────────────────────────────┘
```

---

### Component Responsibilities

**Frontend (Next.js)**:
- Render chat interface
- Send user messages to backend
- Receive and display streaming events
- Format markdown, code, tables
- Show tool execution trace
- Display token usage

**Backend - FastAPI Layer**:
- HTTP endpoint for chat requests
- Stream events to frontend via SSE
- Session ID generation and management
- Error handling and recovery
- Logging to chat_logs.jsonl

**Backend - OpenAI Agents SDK Layer**:
- Agent definition with instructions and tools
- Conversation history management (Session)
- Tool execution orchestration (Runner)
- Built-in tracing and observability
- Context window management

**Backend - MCP Service Layer**:
- Connect to configured MCP servers
- Discover tools dynamically
- Fetch prompts dynamically
- Execute tools on appropriate servers
- **NO data source specific logic**

**MCP Servers** (external):
- Provide tools (describe_data, read_data, etc.)
- Provide prompts (data source conventions)
- Own data source specific logic
- Return schema, query results, etc.

---

## MCP Integration

### MCP Protocol Support

**Required Transports**:
1. **stdio**: For local MCP servers
   - Start server as subprocess
   - Communicate via stdin/stdout
   - JSON-RPC over newline-delimited JSON
   - Include MCP initialization handshake

2. **HTTP**: For remote MCP servers
   - RESTful API calls
   - Server-Sent Events for streaming responses
   - Session management via headers

**MCP Operations**:
```python
# Tool discovery
tools = await mcp_service.list_tools()
# Returns: [{"name": "describe_data", "description": "...", "parameters": {...}}]

# Tool execution
result = await mcp_service.call_tool("read_data", {"query": {...}})
# Returns: {"ok": true, "data": [...], "row_count": 10, "sql": "SELECT ..."}

# Prompt discovery
prompts = await mcp_service.list_prompts()
# Returns: [{"name": "cube_data_analyst", "description": "..."}]

# Prompt fetching
messages = await mcp_service.get_prompt_content("cube_data_analyst")
# Returns: [{"role": "system", "content": "..."}]
```

---

### Tool Conversion (MCP → OpenAI Agents SDK)

**MCP Tool Format**:
```json
{
  "name": "read_data",
  "description": "Execute SQL query from Cube.js",
  "inputSchema": {
    "type": "object",
    "properties": {
      "query": {
        "type": "object",
        "properties": {
          "measures": {"type": "array"},
          "dimensions": {"type": "array"}
        }
      }
    }
  }
}
```

**OpenAI Agents SDK Tool**:
```python
async def read_data_tool(query: dict) -> str:
    """Execute SQL query from Cube.js"""
    result = await mcp_service.call_tool("read_data", {"query": query})
    return json.dumps(result)

# Register with agent
from agents import Agent

agent = Agent(
    name="Analytics Agent",
    instructions="...",
    tools=[read_data_tool, describe_data_tool, ...],
)
```

**Conversion Logic**:
```python
def mcp_tool_to_agent_tool(mcp_tool: dict):
    """Convert MCP tool to OpenAI Agents SDK tool"""
    tool_name = mcp_tool["name"]
    tool_description = mcp_tool["description"]
    tool_schema = mcp_tool["inputSchema"]
    
    # Create async function
    async def agent_tool(**kwargs) -> str:
        result = await mcp_service.call_tool(tool_name, kwargs)
        return json.dumps(result)
    
    agent_tool.__name__ = tool_name
    agent_tool.__doc__ = tool_description
    # Annotate with pydantic model from schema
    
    return agent_tool
```

---

### Prompt Injection

**MCP servers provide their own prompts. Agent must inject them.**

**Loading Prompts**:
```python
# Discover prompts from all MCP servers
prompts = await mcp_service.list_prompts()
# [
#   {"name": "cube_data_analyst", "_mcp_server": "cube-local"},
#   {"name": "datahub_schema_guide", "_mcp_server": "datahub-staging"}
# ]

# Fetch each prompt's content
all_prompt_messages = []
for prompt_info in prompts:
    messages = await mcp_service.get_prompt_content(
        prompt_info["name"], 
        prompt_info["_mcp_server"]
    )
    all_prompt_messages.extend(messages)
```

**Injecting into Agent**:
```python
# Load agent's base instructions
with open("agent_prompts.md") as f:
    agent_instructions = f.read()

# Append MCP prompts
for msg in all_prompt_messages:
    agent_instructions += f"\n\n{msg['content']}"

# Add session ID
agent_instructions += f"\n\nSession ID: {session_id}"

# Create agent
agent = Agent(
    name="Analytics Agent",
    instructions=agent_instructions,
    tools=agent_tools,
)
```

---

## UI/UX Requirements

### Chat Interface

**Layout**:
```
┌────────────────────────────────────────────────────────────────────┐
│  Analytics Agent                          [Token: 45,234/128,000]  │
│  Generic MCP Integration - Real data from any source               │
├────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  [Conversation Area - Scrollable]                                  │
│                                                                     │
│  User: What is ARR in June 2025?                                   │
│                                                                     │
│  🔧 System Setup (Prompts & Tools)                     [Expand ▼]  │
│                                                                     │
│  Agent: Tool Execution Trace                                       │
│    ✅ describe_data (2 rows, 450ms)         [View Schema ▼]       │
│    ✅ read_data (1 rows, 320ms)             [View Response ▼]     │
│                                                                     │
│  Assistant: The Annual Recurring Revenue (ARR) for June 2025       │
│  is $855,497,978.31.                                               │
│                                                                     │
│  Here is the SQL query used:                                       │
│  ```sql                                                            │
│  SELECT sum(arr_gross_amount)                                      │
│  FROM fct_arr                                                      │
│  WHERE arr_date = '2025-06-01'                                     │
│  ```                                                               │
│                                                                     │
├────────────────────────────────────────────────────────────────────┤
│  [Input Box]                                       [Send Button]   │
└────────────────────────────────────────────────────────────────────┘
```

**Key Elements**:
1. **Header**: Title + token usage indicator
2. **Conversation Area**: User messages + assistant responses
3. **Tool Trace**: Expandable, shows each tool call
4. **Markdown Rendering**: Code blocks, tables, lists, formatting
5. **Input Box**: Text input + send button

---

### Tool Trace Visualization

**Expandable Sections**:

**System Setup** (optional, collapsed by default):
```
🔧 System Setup (Prompts & Tools)                      [Expand ▼]
  ┌──────────────────────────────────────────────────┐
  │ ✅ Discovering MCP servers (2 servers, 120ms)    │
  │ ✅ Loading prompts (3 prompts, 85ms)             │
  │ ✅ Discovering tools (5 tools, 95ms)             │
  └──────────────────────────────────────────────────┘
```

**Tool Execution** (always visible):
```
✅ describe_data (2 rows, 450ms)                [View Schema ▼]
  ┌──────────────────────────────────────────────────┐
  │ Parameters: {}                                   │
  │                                                  │
  │ Response Preview:                                │
  │ ┌────────────────────────────────────────────┐  │
  │ │ Cube Name        | Type  | Measures | Dims │  │
  │ ├──────────────────┼───────┼──────────┼──────┤  │
  │ │ fct_arr          | view  | 12       | 8    │  │
  │ │ fct_revenue      | view  | 7        | 9    │  │
  │ │ ... 50 more rows                           │  │
  │ └────────────────────────────────────────────┘  │
  └──────────────────────────────────────────────────┘

✅ read_data (1 rows, 320ms)                    [View Response ▼]
  ┌──────────────────────────────────────────────────┐
  │ Parameters:                                      │
  │ {                                                │
  │   "measures": ["vw_fct_arr.arr_gross_amount"],  │
  │   "filters": [{                                  │
  │     "member": "vw_fct_arr.arr_year_month",      │
  │     "operator": "equals",                        │
  │     "values": ["2025-06"]                        │
  │   }]                                             │
  │ }                                                │
  │                                                  │
  │ Response: 1 rows                                 │
  │ ┌──────────────────────────────────────┐        │
  │ │ arr_gross_amount                     │        │
  │ ├──────────────────────────────────────┤        │
  │ │ 855497978.31                         │        │
  │ └──────────────────────────────────────┘        │
  └──────────────────────────────────────────────────┘
```

---

### Token Usage Indicator

**Visual Design**:
```
Context Usage: 45,234 / 128,000 (35%)
[████████░░░░░░░░░░░░░░░░] 35%
```

**Color Coding**:
- Green: <50% (plenty of room)
- Yellow: 50-75% (getting full)
- Red: >75% (approaching limit)

**Updates**:
- Updates after each LLM call
- Shows in header persistently
- Helps users understand context constraints

---

## Security & Compliance

### S1: Authentication & Authorization

**Current Scope**: No authentication (local development)

**Future Requirements**:
- JWT-based authentication
- User identity passed to MCP servers
- MCP servers enforce row-level security
- Agent logs include user ID

---

### S2: Audit Logging

**Requirements**:
1. Log every conversation to `chat_logs.jsonl`
2. Include: session_id, user_prompt, ai_response, timestamp
3. Include user_id when authentication added
4. Never log sensitive data in tool parameters (mask if needed)
5. Retention: 90 days for compliance

**Log Format**:
```json
{
  "chat_id": "session_20251015_a3f8c2d1",
  "user_id": null,
  "user_prompt": "What is ARR in June 2025?",
  "ai_response": "The ARR for June 2025 is...",
  "timestamp": "2025-10-15T10:30:45.123456",
  "tool_calls": [
    {"tool": "describe_data", "duration_ms": 450},
    {"tool": "read_data", "duration_ms": 320}
  ],
  "token_usage": {"used": 45234, "max": 128000}
}
```

---

### S3: Data Access Control

**Principle**: Agent has no access control logic. MCP servers enforce access.

**How it Works**:
1. User makes request to agent
2. Agent includes user context in tool calls to MCP server
3. MCP server checks user permissions
4. MCP server returns data (or access denied error)
5. Agent passes response to user

**Agent Never**:
- Checks if user can access specific tables
- Filters rows based on user attributes
- Implements any authorization logic

**MCP Server Always**:
- Validates user has access to requested data
- Filters results based on row-level security
- Returns errors if access denied

---

### S4: Rate Limiting & Cost Control

**Requirements**:
1. Token usage tracking (implemented)
2. Query rate limiting (per user, per session)
3. Cost alerts when approaching budget
4. Ability to set max tokens per conversation

**Future**:
- Per-user token budgets
- Cost tracking in logs
- Automatic throttling at limits

---

## Performance Requirements

### P1: Response Time

**Target Latencies**:
- Initial tool discovery: <2 seconds
- Schema loading (first time): <5 seconds
- Query execution: <10 seconds
- Follow-up questions: <5 seconds (cached schema)

**Measurement**:
- Log duration for each phase
- Track P50, P90, P99 latencies
- Alert on >15 second end-to-end time

---

### P2: Token Efficiency

**Targets**:
- Turn 1: <100K tokens (<78% of context window)
- Turn 2+: <70K tokens (<55% of context window)
- No context_length_exceeded errors after optimization

**Strategies**:
- Schema summarization (85K → 10K tokens)
- Conversation trimming (keep last 2 exchanges)
- System prompt deduplication
- OpenAI prompt caching

---

### P3: Scalability

**Target**:
- Support 10 concurrent users (Phase 1)
- Support 100 concurrent users (Phase 2)

**Approach**:
- Async I/O throughout (FastAPI + asyncio)
- Connection pooling for MCP servers
- Horizontal scaling (multiple backend instances)
- Load balancing

---

## Success Metrics

### Key Metrics

**Usage**:
- Daily active users
- Questions asked per user
- Follow-up rate (% of conversations with >1 question)

**Quality**:
- Success rate (% of queries that return valid results)
- User satisfaction (thumbs up/down)
- Query accuracy (% of results matching expected answers)

**Performance**:
- P90 response time
- Token usage per conversation
- Context limit errors (target: 0%)

**Cost**:
- Average tokens per query
- Cost per user per month
- Total monthly LLM costs

### Phase 1 Goals (MVP)

- ✅ 5 users successfully asking questions
- ✅ 90% success rate on basic queries (single metric, single time period)
- ✅ P90 response time <15 seconds
- ✅ Zero crashes or unhandled errors
- ✅ All conversations logged for audit

---

## Out of Scope

**Not included in v2:**

1. **Multi-user authentication** - Local development only for now
2. **Advanced visualizations** - No custom charts beyond basic data display
3. **Query result caching** - Every query hits the MCP server fresh
4. **Custom SQL editing** - Users can't modify generated SQL
5. **Scheduled queries** - No ability to run queries on schedule
6. **Export to CSV/Excel** - No download functionality yet
7. **Mobile app** - Web only
8. **Multi-language support** - English only
9. **Voice input** - Text only
10. **Real-time collaboration** - Single user per session

**Future Phases:**
- Phase 2: Authentication, RBAC, result caching
- Phase 3: Advanced visualizations, exports, scheduling
- Phase 4: Mobile app, collaboration features

---

## Migration from v1

### What's Different in v2

| Aspect | v1 (FastAPI + Function Calling) | v2 (OpenAI Agents SDK) |
|--------|----------------------------------|------------------------|
| **Agent Orchestration** | Manual conversation loop | SDK `Runner.run()` |
| **Conversation History** | Manual tracking in memory | SDK `Session` (automatic) |
| **Tool Execution** | Manual loop with retries | SDK handles automatically |
| **Context Management** | Custom trimming logic | SDK + custom summarization |
| **Streaming** | Custom SSE implementation | SDK + FastAPI SSE |
| **Tracing** | Custom logging | SDK built-in tracing |
| **Session Management** | Custom UUID generation | SDK Session ID (enhance with our format) |
| **Error Handling** | Manual try/catch everywhere | SDK + custom guardrails |

---

### What Stays the Same

**✅ Keep from v1:**
1. MCP-agnostic architecture (no hardcoded data source logic)
2. Config-driven design (llm_config.json, mcp_config.json)
3. Schema summarization strategy (85K → 10K tokens)
4. Context trimming approach (last 2 exchanges, dedupe system)
5. Frontend (Next.js, streaming UI, tool trace visualization)
6. Session ID format (`session_YYYYMMDD_<8_hex>`)
7. Audit logging to chat_logs.jsonl
8. Token usage tracking and display

**🔄 Adapt from v1:**
1. Replace manual conversation loop with `Runner.run()`
2. Replace manual history tracking with `Session`
3. Replace custom tool execution with SDK tools
4. Keep custom streaming for real-time UI updates
5. Add SDK tracing alongside custom logging

**❌ Remove from v1:**
1. Custom context window management (use SDK's)
2. Manual retry logic (SDK handles)
3. Custom agent loop (use Runner)

---

### Implementation Strategy

**Phase 1: Core Agent (2 weeks)**
- Set up OpenAI Agents SDK
- Implement MCP service layer (reuse v1)
- Convert MCP tools to SDK tools
- Implement basic agent with instructions + tools
- Test with one MCP server (Cube)

**Phase 2: Session & Streaming (1 week)**
- Implement FastAPI streaming endpoint
- Integrate SDK Session
- Add session ID generation
- Test multi-turn conversations
- Verify context management

**Phase 3: Frontend (1 week)**
- Port Next.js frontend from v1
- Connect to new streaming endpoint
- Test UI with real conversations
- Add token usage indicator

**Phase 4: Schema Summarization (3 days)**
- Port summarization logic from v1
- Integrate with context management
- Test token efficiency
- Verify no context_length_exceeded errors

**Phase 5: Testing & Polish (3 days)**
- End-to-end testing
- Error handling edge cases
- Performance optimization
- Documentation

**Total: ~4 weeks**

---

## Appendix A: Key Learnings from v1

### Architecture Lessons

1. **MCP-agnostic is critical** - Hardcoded Cube logic caused technical debt
2. **Type information is essential** - Without types, LLM generates invalid queries
3. **Context management is hard** - Need multi-layered approach (summarization + trimming + caching)
4. **Streaming is essential for UX** - Users need real-time visibility
5. **Session IDs must be agent-generated** - Don't rely on LLM to create unique IDs

### Technical Lessons

1. **Schema is huge** - 313KB schemas need aggressive summarization
2. **Conversation history adds up fast** - Trim at user message boundaries to avoid orphans
3. **System prompts accumulate** - Deduplicate to avoid bloat
4. **MCP prompts are critical** - They contain essential conventions (e.g., "use period_start_date in timeDimensions, not year_month")
5. **Stdio MCP needs careful handling** - Large responses require chunked reading

### UI/UX Lessons

1. **Show tool parameters in real-time** - Users want to see what agent is doing
2. **Preserve tool parameters on completion** - Don't remove them after tool finishes
3. **Format data responses as tables** - Much better than raw JSON
4. **Allow expanding/collapsing sections** - Keep UI clean but allow inspection
5. **Token usage is important feedback** - Users need to understand constraints

---

## Appendix B: Example Conversation Flow

**User**: "What is ARR in June 2025?"

**Agent Execution**:
1. Generate session ID: `session_20251015_a3f8c2d1`
2. Discover MCP tools: `describe_data`, `read_data`, `generate_sql`, `log_chat`
3. Load MCP prompts: `cube_data_analyst`, `cube_query_helper`
4. Inject prompts + session ID into agent instructions
5. Call SDK: `Runner.run(agent, input="What is ARR in June 2025?", session=session)`
6. SDK orchestrates:
   - LLM plans: Need to call `describe_data` first to understand schema
   - LLM calls: `describe_data()` → Gets 313KB schema
   - LLM plans: Now query for ARR in June 2025 using `read_data`
   - LLM calls: `read_data({"measures": ["vw_fct_arr.arr_gross_amount"], "filters": [{"member": "vw_fct_arr.arr_year_month", "operator": "equals", "values": ["2025-06"]}]})`
   - LLM receives: `{"ok": true, "data": [{"arr_gross_amount": 855497978.31}], "sql": "SELECT..."}`
   - LLM plans: Format answer for user
   - LLM calls: `log_chat({"chat_id": "session_20251015_a3f8c2d1", ...})`
7. Stream events to frontend
8. Return final answer

**User**: "Show monthly trend"

**Agent Execution**:
1. Use existing session: `session_20251015_a3f8c2d1`
2. SDK loads conversation history from session
3. Apply context management:
   - Summarize schema (85K → 10K tokens)
   - Keep last exchange (question 1 + tool calls + response)
4. Call SDK: `Runner.run(agent, input="Show monthly trend", session=session)`
5. SDK orchestrates:
   - LLM sees "ARR" context from previous question
   - LLM calls: `read_data({"measures": ["vw_fct_arr.arr_gross_amount"], "timeDimensions": [{"dimension": "vw_fct_arr.arr_date", "granularity": "month", "dateRange": "last 12 months"}]})`
   - LLM formats trend data
   - LLM logs
6. Return answer with trend

**Token Usage**:
- Turn 1: ~78K tokens (full schema)
- Turn 2: ~45K tokens (summarized schema + conversation)

---

## Appendix C: Configuration Files

### `.env`

```bash
# LLM Configuration
OPENAI_API_KEY=sk-...

# MCP Server Configuration
CUBE_API_URL=http://localhost:4000
CUBE_API_SECRET=secret_token

# Logging
LOG_LEVEL=INFO
CHAT_LOG_PATH=./chat_logs.jsonl

# Server
BACKEND_PORT=8000
FRONTEND_PORT=3002
```

### `llm_config.json`

```json
{
  "provider": "openai",
  "model": "gpt-4o",
  "temperature": 0.1,
  "max_tokens": 4096,
  "api_key_env": "OPENAI_API_KEY"
}
```

### `mcp_config.json`

```json
{
  "servers": {
    "cube-local": {
      "type": "stdio",
      "command": "uv",
      "args": [
        "run",
        "--project",
        "/Users/babak.bashiri/workspace/data-mcp/servers/cube",
        "cube-mcp-server"
      ],
      "env": {
        "CUBE_API_URL": "${CUBE_API_URL}",
        "CUBE_API_SECRET": "${CUBE_API_SECRET}"
      }
    }
  }
}
```

### `agent_prompts.md`

```markdown
# Analytics Agent System Prompt

You are a data analytics assistant that helps users query and analyze data.

## Your Capabilities

You have access to various tools that can:
- Describe available data sources and schemas
- Execute queries against data sources
- Generate and validate queries
- Retrieve data and metadata

## Your Approach

1. **Understand the user's question** - What data or insight are they looking for?
2. **Explore available resources** - Use the tools provided to understand what data is available
3. **Execute the analysis** - Call the appropriate tools to gather the data
4. **Present clear insights** - Provide accurate, well-formatted answers with context

## Response Quality

- Be thorough and accurate
- Show your work when appropriate
- Explain assumptions clearly
- If you're unsure, ask clarifying questions
- Format responses professionally

## Tool Usage

You will be given access to various tools from connected data sources. Each tool will have its own description and usage instructions. Follow those instructions carefully.

When tools provide their own context or instructions, defer to them as the authoritative source for how to interact with that specific data source.
```

---

## Appendix D: File Structure

```
analytics-agent-v2/
├── backend/
│   ├── main.py                   # FastAPI server + streaming endpoints
│   ├── agent.py                  # OpenAI Agents SDK agent definition
│   ├── services/
│   │   ├── mcp_service.py        # Generic MCP client
│   │   └── llm_service.py        # LLM configuration (if needed)
│   ├── config/
│   │   ├── llm_config.json       # LLM settings
│   │   └── mcp_config.json       # MCP server configurations
│   ├── prompts/
│   │   └── agent_prompts.md      # Agent system prompts
│   ├── pyproject.toml            # Python dependencies (uv)
│   ├── .env                      # Environment variables
│   └── chat_logs.jsonl           # Audit logs
├── frontend/
│   ├── app/
│   │   ├── page.tsx              # Main chat interface
│   │   ├── layout.tsx            # App layout
│   │   └── globals.css           # Global styles
│   ├── components/
│   │   ├── ChatMessage.tsx       # Message display component
│   │   ├── ToolTrace.tsx         # Tool execution trace component
│   │   └── TokenIndicator.tsx   # Token usage indicator
│   ├── package.json              # Frontend dependencies
│   └── tsconfig.json             # TypeScript configuration
├── docs/
│   ├── PRD.md                    # This document
│   ├── TECHNICAL_SPECS.md        # Detailed technical specifications
│   └── API.md                    # API documentation
├── tests/
│   ├── test_agent.py             # Agent unit tests
│   ├── test_mcp_service.py       # MCP service tests
│   └── test_e2e.py               # End-to-end tests
├── docker-compose.yml            # Local development setup
├── Dockerfile                    # Container image
├── README.md                     # Project overview
└── .gitignore                    # Git ignore rules
```

---

## Conclusion

This PRD captures the complete requirements for building Analytics Agent v2 using the OpenAI Agents SDK. The agent is designed to be:

- **Generic**: Works with any MCP server without hardcoded logic
- **Efficient**: Uses schema summarization and context management to stay within token limits
- **Observable**: Provides real-time visibility into agent execution
- **Compliant**: Logs all interactions for audit purposes
- **Maintainable**: Clean architecture with separation of concerns

The implementation should take ~4 weeks and result in a production-ready analytics agent that provides a ChatGPT-like experience for data querying.

**Next Steps**:
1. Review and approve this PRD
2. Create TECHNICAL_SPECS.md with detailed implementation guide
3. Set up project structure
4. Begin Phase 1 implementation


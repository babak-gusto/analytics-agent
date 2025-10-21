# MCP-Agnostic Architecture

## Core Principle

**The agent must have ZERO hardcoded knowledge of specific MCP servers, tools, or data structures.**

This means the agent can work with ANY MCP server without code changes - whether it's connecting to Cube.js, DataHub, Snowflake, dbt, or any future data source.

## Why This Matters

1. **Flexibility**: Add/remove/swap MCP servers by just updating config
2. **Maintainability**: No code changes needed when MCP servers change
3. **Scalability**: Works with any number and type of MCP servers
4. **Future-proof**: New MCP servers work automatically

## What Is Allowed ✅

The agent CAN:
- Discover tools dynamically via `tools/list` MCP call
- Call any tool with any arguments
- Pass through tool results to OpenAI
- Handle errors generically
- Truncate large outputs based on size alone
- Log tool names and execution times

## What Is Forbidden ❌

The agent MUST NOT:
- Check for specific tool names (e.g., `if tool_name == "describe_data"`)
- Inspect data structure (e.g., `if "cubes" in result`)
- Implement tool-specific logic (e.g., custom summarization for certain tools)
- Know about specific MCP servers (e.g., "cube-mcp-server")
- Make assumptions about data formats

## Implementation Examples

### ❌ WRONG - Hardcoded Tool Knowledge
```python
# This violates MCP-agnostic design!
if function_name == "describe_data" and "cubes" in result:
    summary = summarize_schema(result)
    return summary
```

### ✅ CORRECT - Generic Handling
```python
# This respects MCP-agnostic design
if len(output_str) > MAX_SIZE:
    logger.warning(f"Tool {function_name} output exceeds limit")
    return {
        "error": "Output too large",
        "message": "Please refine your query",
        "original_size_bytes": len(output_str)
    }
```

## Handling Large Outputs

### The Problem
OpenAI has a 512KB limit for tool outputs. Some tools (like schema discovery) may return larger responses.

### ❌ WRONG Solution - Tool-Specific Summarization
```python
# Don't do this!
if function_name == "describe_data":
    from utils.cube_summarizer import summarize_cube_schema
    return summarize_cube_schema(result)
```

### ✅ CORRECT Solution - Generic Truncation
```python
# Do this instead
MAX_TOOL_OUTPUT_SIZE = 400000  # 400KB

if len(output_str) > MAX_TOOL_OUTPUT_SIZE:
    return json.dumps({
        "error": "Output too large",
        "message": f"Tool output was {len(output_str)} bytes, exceeding limit. "
                   "Please refine your query to request less data.",
        "original_size_bytes": len(output_str),
        "truncated_preview": output_str[:1000] + "..."
    })
```

## Why Truncation Over Summarization?

### Truncation (✅ Preferred)
- **Generic**: Works with any tool, any data structure
- **Transparent**: User knows data was truncated
- **Guidance**: Error message tells user how to fix it
- **MCP-Agnostic**: No hardcoded tool knowledge

### Summarization (❌ Avoid)
- **Tool-Specific**: Requires knowledge of data structure
- **Brittle**: Breaks when tool output format changes
- **Opaque**: User doesn't know what was lost
- **Violates Architecture**: Hardcodes MCP server knowledge

## Alternative Solutions

If truncation becomes a real problem, there are MCP-agnostic solutions:

### 1. Let MCP Servers Handle It
MCP servers can implement pagination or summarization in their tools:
```json
{
  "name": "describe_data",
  "description": "Get data schema. Use 'summary=true' for high-level overview.",
  "parameters": {
    "summary": {"type": "boolean", "description": "Return summarized schema"}
  }
}
```

### 2. Agent Prompts Guide Behavior
The agent's system prompt can guide it to request less data:
```
When exploring data schemas:
1. First, ask for a summary or list of available tables
2. Then, request details about specific tables
3. Avoid requesting full schemas for all tables at once
```

### 3. Streaming Responses (Future)
Some MCP protocols may support streaming large responses in chunks.

## Configuration is Key

All MCP-specific knowledge belongs in configuration:

```json
{
  "servers": {
    "cube-analytics": {
      "type": "stdio",
      "command": "cube-mcp-server",
      "env": {
        "CUBE_API_URL": "https://...",
        "CUBE_API_SECRET": "${CUBE_API_SECRET}"
      }
    }
  }
}
```

The agent code never mentions "cube", "analytics", or any server-specific details.

## Code Review Checklist

When reviewing agent code, reject PRs that:
- [ ] Check for specific tool names
- [ ] Inspect result data structures
- [ ] Import tool-specific utilities
- [ ] Reference specific MCP server names
- [ ] Implement custom logic for certain tools

Accept PRs that:
- [x] Handle all tools generically
- [x] Use size-based truncation
- [x] Log without assuming tool semantics
- [x] Work with any MCP server

## Current Implementation

The agent currently implements MCP-agnostic design correctly:

1. **Tool Discovery**: `mcp_service.list_tools()` - works with any MCP server
2. **Tool Execution**: `mcp_service.call_tool(name, args)` - no tool-specific logic
3. **Large Output Handling**: Size-based truncation with generic error message
4. **Configuration**: All MCP servers defined in `mcp_config.json`

See `backend/services/agent_service.py:312-350` for the correct implementation.

## References

- **MCP Protocol Spec**: https://spec.modelcontextprotocol.io/
- **OpenAI Function Calling**: https://platform.openai.com/docs/guides/function-calling
- **Agent Service Implementation**: `backend/services/agent_service.py`
- **MCP Service Implementation**: `backend/services/mcp_service.py`
- **Configuration**: `backend/config/mcp_config.json`



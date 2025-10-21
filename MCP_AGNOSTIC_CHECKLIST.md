# MCP-Agnostic Design Validation Checklist

Use this checklist to verify that your implementation is truly MCP-agnostic and follows the architecture principles.

---

## Code Review Checklist

### ✅ Agent Code (`agent.py`, `main.py`)

**Agent has NO knowledge of:**
- [ ] No imports from specific MCP servers (e.g., `from cube_mcp_server import ...`)
- [ ] No hardcoded tool names in code (e.g., `if tool == "describe_data"`)
- [ ] No data source concepts in code (e.g., `cubes`, `measures`, `dimensions`, `datasets`)
- [ ] No MCP-specific logic (e.g., parsing Cube.js responses)
- [ ] No tool name matching or filtering logic

**Agent ONLY uses:**
- [ ] Generic `Agent` from OpenAI SDK
- [ ] `mcp_servers` parameter for configuration
- [ ] Generic analytics instructions from markdown file
- [ ] Session management via SDK `Session`

### ✅ Agent Instructions (`backend/prompts/agent_prompts.md`)

**Instructions are generic:**
- [ ] No mention of "Cube.js", "DataHub", "Snowflake", etc.
- [ ] No mention of specific tool names (`describe_data`, `read_data`, etc.)
- [ ] No mention of data source concepts (`cubes`, `measures`, `dimensions`)
- [ ] No mention of "MCP" or "Model Context Protocol"
- [ ] Focus on analytics skills, not tool usage

**Instructions describe:**
- [ ] The agent's role as an analytics assistant
- [ ] How to approach data questions generically
- [ ] How to present results clearly
- [ ] General principles of tool usage (without naming specific tools)

### ✅ Configuration Files

**MCP Config (`config/mcp_config.json`):**
- [ ] Defines MCP servers as configuration (not in code)
- [ ] Can add/remove/swap servers without code changes
- [ ] Environment variables used for secrets

**LLM Config (`config/llm_config.json`):**
- [ ] Provider and model configurable
- [ ] No hardcoded OpenAI assumptions in code

### ✅ Tests

**Tests validate MCP-agnosticism:**
- [ ] Tests work with mock MCP servers
- [ ] Tests don't assume specific tool names
- [ ] Can swap real MCP server for mock without test changes
- [ ] Tests verify agent uses SDK discovery, not hardcoded tools

---

## Grep Tests

Run these commands to verify no hardcoded knowledge:

```bash
cd analytics-agent-v2/backend

# Should find ZERO matches (or only in comments/docs):

# 1. Check for Cube.js concepts
grep -r "cube\|measure\|dimension" agent.py main.py prompts/
# Expected: No matches (or only in comments explaining what NOT to do)

# 2. Check for specific tool names
grep -r "describe_data\|read_data\|generate_sql" agent.py main.py prompts/
# Expected: No matches (or only in comments)

# 3. Check for DataHub concepts
grep -r "dataset\|lineage\|glossary" agent.py main.py prompts/
# Expected: No matches

# 4. Check for MCP awareness
grep -r "tools/list\|tools/call\|MCP" agent.py main.py prompts/
# Expected: Only in comments explaining architecture

# 5. Check for hardcoded queries
grep -r "timeDimensions\|granularity" agent.py main.py
# Expected: No matches
```

---

## Functional Tests

### Test 1: Swap MCP Server

**Goal**: Verify agent works with different MCP servers without code changes.

**Steps**:
1. Configure agent with Cube MCP server
2. Ask: "What data is available?"
3. Note the response
4. Swap config to use DataHub MCP server (or mock)
5. Ask same question
6. Verify agent works identically (different data, same behavior)

**Success Criteria**:
- [ ] No code changes required
- [ ] Only config file changed
- [ ] Agent behavior is identical
- [ ] No errors about missing tools

### Test 2: Mock MCP Server

**Goal**: Verify agent works with test MCP server.

**Steps**:
1. Create simple mock MCP server with tools:
   - `get_schema` (returns fake schema)
   - `execute_query` (returns fake data)
2. Update config to use mock server
3. Ask data questions
4. Verify agent discovers and uses mock tools

**Success Criteria**:
- [ ] Agent discovers mock tools
- [ ] Agent uses mock tools to answer questions
- [ ] No errors about unexpected tool names
- [ ] Agent doesn't assume specific tool names exist

### Test 3: Add New MCP Server

**Goal**: Verify agent automatically uses new data source.

**Steps**:
1. Agent configured with Cube MCP server
2. Ask: "What is revenue?" → Gets data from Cube
3. Add Snowflake MCP server to config
4. Restart agent
5. Ask: "What is revenue?" → Agent can choose between sources

**Success Criteria**:
- [ ] No code changes required
- [ ] Agent discovers tools from both servers
- [ ] Agent can use tools from either server
- [ ] No conflicts or tool name collisions

---

## Architecture Validation

### Dependency Graph

**Correct dependencies:**
```
Agent ──depends on──> OpenAI SDK ──uses──> MCP Protocol ──connects to──> MCP Servers
  │
  └──does NOT depend on──> MCP Servers (config only!)
```

**Incorrect dependencies (should NOT exist):**
```
Agent ──imports──> Cube MCP Server ❌
Agent ──knows about──> describe_data tool ❌
Agent ──has logic for──> Cube.js queries ❌
```

### Checklist:
- [ ] Agent only imports from OpenAI SDK
- [ ] Agent receives MCP servers as constructor parameter
- [ ] Agent has no knowledge of what tools will be discovered
- [ ] MCP prompts are loaded dynamically, not hardcoded

---

## Documentation Validation

### PRD & Specs

- [ ] PRD explains MCP-agnostic principle clearly
- [ ] Technical specs show NO hardcoded tool logic
- [ ] Examples use generic instructions
- [ ] Anti-patterns are documented

### Code Comments

- [ ] Comments explain WHY agent is generic (not just WHAT)
- [ ] Comments warn against adding hardcoded tool logic
- [ ] Comments link to MCP-agnostic design principles

---

## Migration from v1 Validation

If migrating from v1, verify these are REMOVED:

- [ ] Custom `MCP_service.py` with `list_tools()` / `call_tool()` (SDK does this now)
- [ ] Manual tool conversion functions (SDK does this now)
- [ ] Tool name matching logic (e.g., `if "describe" in tool_name`)
- [ ] Hardcoded tool execution code
- [ ] Schema parsing logic specific to Cube.js

---

## Red Flags 🚩

If you see any of these, the design is NOT MCP-agnostic:

### 🚩 Hardcoded Tool Names
```python
# ❌ BAD
if user_query.contains("schema"):
    schema = await agent.call_tool("describe_data")
```

### 🚩 Data Source Concepts in Code
```python
# ❌ BAD
def parse_cube_response(response):
    cubes = response["cubes"]
    for cube in cubes:
        measures = cube["measures"]
```

### 🚩 Tool-Specific Instructions
```python
# ❌ BAD
instructions = """
First call describe_data to get the schema.
Then call read_data with measures and dimensions.
"""
```

### 🚩 MCP Server Imports
```python
# ❌ BAD
from cube_mcp_server import CubeMCPServer
from cube_mcp_server.tools import describe_data
```

### 🚩 Conditional Logic Based on Server Type
```python
# ❌ BAD
if server_type == "cube":
    result = format_cube_response(data)
elif server_type == "datahub":
    result = format_datahub_response(data)
```

---

## Success Criteria Summary

**Your implementation is MCP-agnostic if:**

1. ✅ Agent code has ZERO data source specific logic
2. ✅ Agent instructions are generic analytics guidance
3. ✅ MCP servers are configured, not imported
4. ✅ Can swap MCP servers by changing config only
5. ✅ Agent works with mock MCP servers
6. ✅ Grep tests find no hardcoded tool names or concepts
7. ✅ Adding new MCP server requires no code changes
8. ✅ Tests don't assume specific MCP servers exist

**Your implementation is NOT MCP-agnostic if:**

1. ❌ Agent imports from MCP servers
2. ❌ Agent has if/else logic for different server types
3. ❌ Agent instructions mention specific tool names
4. ❌ Agent parses MCP responses with data-source specific logic
5. ❌ Tests break when swapping MCP servers
6. ❌ Code contains "cube", "measure", "dimension" (except comments)

---

## Continuous Validation

Add this to your CI/CD pipeline:

```bash
#!/bin/bash
# scripts/validate_mcp_agnostic.sh

echo "🔍 Validating MCP-agnostic design..."

# Check for hardcoded data source concepts
if grep -r "cube\|measure\|dimension" backend/agent.py backend/main.py | grep -v "# "; then
    echo "❌ Found hardcoded data source concepts in agent code"
    exit 1
fi

# Check for specific tool names
if grep -r "describe_data\|read_data" backend/agent.py backend/main.py | grep -v "# "; then
    echo "❌ Found hardcoded tool names in agent code"
    exit 1
fi

# Check that agent uses SDK's mcp_servers parameter
if ! grep -q "mcp_servers=" backend/agent.py; then
    echo "❌ Agent not using SDK's mcp_servers parameter"
    exit 1
fi

echo "✅ MCP-agnostic design validated!"
```

---

## Review Questions

Ask yourself these questions during code review:

1. **"Can I swap Cube.js for DataHub without changing agent code?"**
   - If no: Design is not MCP-agnostic

2. **"Does the agent know what tools will be available?"**
   - If yes: Design is not MCP-agnostic

3. **"Could I test this agent with a mock MCP server?"**
   - If no: Design is not MCP-agnostic

4. **"Does the agent have special logic for different data sources?"**
   - If yes: Design is not MCP-agnostic

5. **"Are MCP servers discovered at runtime or hardcoded at compile time?"**
   - If hardcoded: Design is not MCP-agnostic

---

## Conclusion

**MCP-agnostic design is critical for maintainability, testability, and flexibility.**

The agent should be as generic as a web browser:
- A browser doesn't know what websites exist
- A browser doesn't have special logic for specific sites
- A browser works with any HTTP server

Similarly, your analytics agent:
- Doesn't know what MCP servers exist
- Doesn't have special logic for specific MCP servers
- Works with any MCP-compliant server

**This checklist ensures your design maintains this principle throughout development.**

---

**Last Updated**: October 2025  
**Version**: 2.0.0

